"""RL agent: same actions, same shield, same objective as the search. The shield's mask is part of the policy, so the
agent can never even sample a blocked action."""

import argparse
import json
import time

import gymnasium as gym
import numpy as np

from ..config import ROOT
from ..forecast.models import load
from ..safety.actions import ACTIONS
from ..sim.demand import SCENARIOS, perturbed_behaviour
from .loop import Evening
from .objective import cost, tally

RL_TRAIN_SEED = 50_000


def observation(ctx, use_forecast=True):
    b, m = ctx.belief, ctx.twin.st.monitored
    c = b.controls
    f = ctx.forecast
    fc = np.concatenate([f.upper[:, m].ravel(), f.median[1, m]]) if use_forecast else np.zeros(4 * len(m))
    glob = [
        c.entry,
        c.hold,
        c.oneway == 1,
        c.oneway == 2,
        c.reroute == 1,
        c.reroute == 2,
        c.stagger,
        c.staff == 1,
        c.staff == 2,
        b.closed_fob > 0,
        b.pending_change,
        b.train_waiting,
        b.missing,
        b.uncertainty / 3 if use_forecast else 0,
        b.minute / 240,
    ]
    return np.concatenate(
        [b.density[m] / 4, (ctx.history[-1] - ctx.history[-4])[m] / 2, fc / 4, glob]
    ).astype(np.float32)


class StationEnv(gym.Env):
    metadata = {}

    def __init__(self, use_forecast=True, seed0=RL_TRAIN_SEED, forecaster=None):
        self.use_forecast, self.next_seed = use_forecast, seed0
        self.fc = forecaster or load()
        n = 35
        self.observation_space = gym.spaces.Box(-10, 10, (n * 6 + 15,), np.float32)
        self.action_space = gym.spaces.Discrete(len(ACTIONS))

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        s = self.next_seed
        self.next_seed += 2
        self.ev = Evening(SCENARIOS[(s // 2) % len(SCENARIOS)], s, self.fc, perturbed_behaviour(s))
        self._look()
        return self.obs, {}

    def _look(self):
        """Move to the next minute; the shield's own corrections are applied before the agent is asked."""
        ctx = self.ev.observe()
        forced, _ = ctx.shield.forced(ctx.belief)
        if forced:
            self.ev.act(forced, "safety layer")
            ctx.belief.controls = self.ev.real.controls
        self.obs = np.clip(observation(ctx, self.use_forecast), -10, 10)

    def action_masks(self):
        return self.ev.shield.mask(self.ev.ctx.belief)

    def step(self, a):
        before = tally(self.ev.real)
        act, _, _ = self.ev.act(ACTIONS[int(a)])
        self._look()
        r = -cost(before, tally(self.ev.real), act != "noop") / 50
        return self.obs, float(np.clip(r, -20, 0)), self.ev.done, False, {}


class RLPolicy:
    needs_forecast = True

    def __init__(self, name="rl", use_forecast=True):
        from sb3_contrib import MaskablePPO

        self.name, self.use_forecast = name, use_forecast
        self.model = MaskablePPO.load(ROOT / f"models/{name}.zip", device="cpu")

    def decide(self, ctx):
        o = np.clip(observation(ctx, self.use_forecast), -10, 10)
        a, _ = self.model.predict(o, action_masks=ctx.shield.mask(ctx.belief), deterministic=True)
        return ACTIONS[int(a)]


def _make(uf, s0):
    def f():
        import torch

        torch.set_num_threads(1)
        return StationEnv(uf, s0)

    return f


def train(steps, use_forecast=True, name="rl", envs=2):
    import torch
    from sb3_contrib import MaskablePPO
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor

    torch.set_num_threads(1)
    venv = VecMonitor(SubprocVecEnv([_make(use_forecast, RL_TRAIN_SEED + i) for i in range(envs)]))
    model = MaskablePPO(
        "MlpPolicy",
        venv,
        n_steps=720,
        batch_size=240,
        n_epochs=6,
        gamma=0.97,
        gae_lambda=0.92,
        learning_rate=3e-4,
        ent_coef=0.005,
        seed=0,
        policy_kwargs=dict(net_arch=[128, 128]),
        device="cpu",
    )
    # start close to 'do nothing': an untrained agent that presses every button is a poor teacher
    with torch.no_grad():
        model.policy.action_net.bias[0] += 3.0  # type: ignore[index,operator]
    t = time.time()
    curve = []

    from stable_baselines3.common.callbacks import BaseCallback

    class Log(BaseCallback):
        def _on_rollout_end(self):
            b = self.model.ep_info_buffer
            if b:
                curve.append((int(self.num_timesteps), round(float(np.mean([e["r"] for e in b])), 2)))
                if len(curve) % 10 == 0:
                    print(name, curve[-1], round(time.time() - t), "s", flush=True)

        def _on_step(self):
            return True

    model.learn(steps, callback=Log())
    model.save(ROOT / f"models/{name}.zip")
    (ROOT / f"results/{name}_training.json").write_text(
        json.dumps(dict(steps=steps, seconds=round(time.time() - t), curve=curve))
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--steps", type=int, default=250_000)
    p.add_argument("--no-forecast", action="store_true")
    a = p.parse_args()
    train(a.steps, not a.no_forecast, "rl_no_forecast" if a.no_forecast else "rl")
