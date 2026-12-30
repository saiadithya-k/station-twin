"""Simulated camera counts: noisy, late, sometimes missing, sometimes wrong. No images, no identities."""
import numpy as np


def occlusion(rho, strength=0.25):
    """People hide each other in a dense crowd, so cameras undercount (strength is assumed)."""
    return 1 - strength * np.clip((rho - 1) / 4, 0, 1)


class CameraCounts:
    def __init__(self, st, seed, faulty=False):
        self.st = st; self.rng = np.random.default_rng([seed, 55])
        n = st.n
        self.gain = np.exp(self.rng.normal(0, .05, n))       # small fixed calibration error per camera
        self.strength = self.rng.uniform(.15, .35)
        self.down_until = np.zeros(n); self.fault = np.zeros(n, int); self.fault_from = np.full(n, 1e9)
        self.last = np.full(n, np.nan); self.faulty = faulty
        if faulty:
            k = self.rng.choice(st.monitored, int(.35 * len(st.monitored)), replace=False)
            self.fault[k] = self.rng.integers(1, 5, len(k))  # 1 dead, 2 frozen, 3 reads half, 4 reads 60% high
            self.fault_from[k] = self.rng.uniform(40, 120, len(k))

    def read(self, sim):
        """Counts as they were 20 seconds ago. NaN = no reading."""
        st, r = self.st, self.rng
        true = sim.N_lag
        t = sim.minute
        z = true * occlusion(true / st.area, self.strength) * self.gain * np.exp(r.normal(0, .12, st.n)) + r.normal(0, 1.0, st.n)
        z = np.round(np.clip(z, 0, None))
        start = (r.random(st.n) < .003) & (self.down_until < t)
        self.down_until[start] = t + r.uniform(3, 15, start.sum())
        z[(self.down_until >= t) | (r.random(st.n) < .02)] = np.nan
        on = t >= self.fault_from
        z = np.where(on & (self.fault == 3), z * .5, np.where(on & (self.fault == 4), z * 1.6, z))
        frozen = on & (self.fault == 2)
        z = np.where(frozen, self.last, z)
        z[on & (self.fault == 1)] = np.nan
        self.last = np.where(frozen, self.last, z)
        z[st.kind == 0] = np.nan
        return z
