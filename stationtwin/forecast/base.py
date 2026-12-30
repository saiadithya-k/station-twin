"""Forecast container and the forecasters that need no training."""
from dataclasses import dataclass
import numpy as np

HORIZONS = (5, 10, 15)


@dataclass
class Forecast:
    """People/m2 per cell. Entry h is the highest density expected in the five minutes ending h minutes ahead,
    because a short spike on a landing matters even if it is gone at the exact minute h."""
    lower: np.ndarray        # [3, cells]
    median: np.ndarray
    upper: np.ndarray
    horizons: tuple = HORIZONS

    @property
    def width(self):
        """Uncertainty where it matters: interval width at the cell with the highest forecast, 10 minutes ahead."""
        c = int(self.median[1].argmax())
        return float(self.upper[1, c] - self.lower[1, c])


def rollout_peaks(sim, minutes=15):
    """Highest density per cell in each 5-minute window of a simulated future, under the current controls."""
    out = np.zeros((3, sim.st.n))
    for m in range(minutes):
        sim.part(12)
        if sim.done:
            break
        out[m // 5] = np.maximum(out[m // 5], sim.density)
    out[:, sim.st.kind == 0] = 0
    return out


class LastValue:
    """'Nothing will change': the simplest forecast. Bands come from conformal calibration."""
    name = "last_value"

    def raw(self, ctx):
        return np.repeat(ctx.belief.density[None], 3, 0)


class TwinRollout:
    """Physics forecast: copy the digital twin and let it run."""
    name = "twin_rollout"

    def raw(self, ctx):
        return rollout_peaks(ctx.twin.sim.future_copy(15))


class Oracle:
    """Perfect foresight: copies the real station. Impossible in practice, used only as an upper bound."""
    name = "oracle"

    def __call__(self, ctx):
        p = rollout_peaks(ctx.real.future_copy(15))
        return Forecast(p, p, p)
