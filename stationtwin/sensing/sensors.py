"""Camera counts: late, sometimes missing, sometimes wrong. No images, no identities.

The size of the counting error is not invented. It follows the errors of a real pretrained counter (DM-Count) measured on
498 public photos (data/real/counting_errors.csv, made by stationtwin.vision.evaluate). Each camera gets its own error,
because one camera looks at one scene all evening; 30% of the variance is redrawn every minute (assumed split).
"""

import numpy as np

COUNT_KNOTS = np.array([0.0, 36.0, 89.0, 157.0, 259.0, 600.0])  # people in view
LOG_ERROR_SD = np.array(
    [0.085, 0.085, 0.110, 0.138, 0.173, 0.208]
)  # spread of log(predicted / true), measured
LOG_ERROR_MEAN = np.array(
    [-0.038, -0.038, -0.046, -0.052, -0.078, -0.077]
)  # real counters undercount crowds, measured


def error_sd(n):
    return np.interp(n, COUNT_KNOTS, LOG_ERROR_SD)


def error_mean(n):
    return np.interp(n, COUNT_KNOTS, LOG_ERROR_MEAN)


class CameraCounts:
    def __init__(self, st, seed, faulty=False, error_scale=1.0, loss=0.0):
        self.scale = error_scale
        self.lost = np.random.default_rng([seed, 56]).random(st.n) < loss  # cameras that never report
        self.st = st
        self.rng = np.random.default_rng([seed, 55])
        n = st.n
        self.offset = self.rng.normal(0, 1, n)  # each camera's own persistent error, in standard deviations
        self.down_until = np.zeros(n)
        self.fault = np.zeros(n, int)
        self.fault_from = np.full(n, 1e9)
        self.last = np.full(n, np.nan)
        self.faulty = faulty
        if faulty:
            k = self.rng.choice(st.monitored, int(0.35 * len(st.monitored)), replace=False)
            self.fault[k] = self.rng.integers(
                1, 5, len(k)
            )  # 1 dead, 2 frozen, 3 reads half, 4 reads 60% high
            self.fault_from[k] = self.rng.uniform(40, 120, len(k))

    def read(self, sim):
        """Counts as they were 20 seconds ago. NaN = no reading."""
        st, r = self.st, self.rng
        true = sim.N_lag
        t = sim.minute
        e = np.sqrt(0.7) * self.offset + np.sqrt(0.3) * r.normal(0, 1, st.n)
        z = true * np.exp(error_mean(true) + self.scale * error_sd(true) * e) + r.normal(0, 1.0, st.n)
        z = np.round(np.clip(z, 0, None))
        start = (r.random(st.n) < 0.003) & (self.down_until < t)
        self.down_until[start] = t + r.uniform(3, 15, start.sum())
        z[(self.down_until >= t) | (r.random(st.n) < 0.02)] = np.nan
        on = t >= self.fault_from
        z = np.where(on & (self.fault == 3), z * 0.5, np.where(on & (self.fault == 4), z * 1.6, z))
        frozen = on & (self.fault == 2)
        z = np.where(frozen, self.last, z)
        z[on & (self.fault == 1)] = np.nan
        self.last = np.where(frozen, self.last, z)
        z[(st.kind == 0) | self.lost] = np.nan
        return z
