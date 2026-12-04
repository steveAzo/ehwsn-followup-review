"""Harvested-energy predictors for Part II (one-step-ahead, fixed slots).

Every predictor takes E, a (days x N) array of harvested energy per slot, and returns P of the same shape,
where P[d, n] predicts E[d, n] using only data available at the end of slot n-1 of day d (for n = 0, the end of
the previous day). Rows without enough history are NaN. Parameters default to the values the original papers
report; tuned values come from a separate tuning year.
"""
import numpy as np


def flat_history(E):
    """Slot series in time order, with P index t predicting flat[t] from flat[:t]."""
    return E.reshape(-1)


def persistence_last(E):
    """Next slot equals the last observed slot (naive short-term baseline)."""
    f = flat_history(E)
    p = np.full_like(f, np.nan)
    p[1:] = f[:-1]
    return p.reshape(E.shape)


def persistence_yesterday(E):
    """Next slot equals the same slot yesterday (naive daily baseline)."""
    P = np.full_like(E, np.nan)
    P[1:] = E[:-1]
    return P


def ewma(E, alpha=0.5):
    """Kansal et al. 2007: per-slot exponentially weighted average over past days (no intra-day correction)."""
    P = np.full_like(E, np.nan)
    P[1] = E[0]
    for d in range(2, E.shape[0]):
        P[d] = alpha * P[d - 1] + (1 - alpha) * E[d - 1]
    return P


def wcma(E, alpha=0.7, D=4, K=3):
    """Piorno et al. 2009: alpha * E(d, n-1) + (1 - alpha) * M_D(d, n) * GAP_K, with GAP_K the
    distance-weighted mean of the ratios E(d, j) / M_D(d, j) over the last K slots of the current day."""
    days, N = E.shape
    f = flat_history(E)
    P = np.full_like(E, np.nan)
    w = np.arange(1, K + 1, dtype=float)  # closer slots weigh more
    for d in range(D, days):
        M = E[d - D:d].mean(axis=0)  # M_D(d, n) for every slot
        for n in range(N):
            t = d * N + n
            last = f[t - 1]
            v = []
            for k in range(K, 0, -1):  # slots n-K .. n-1 of the current day (may reach into yesterday)
                j = t - k
                dj, nj = divmod(j, N)
                mj = E[max(dj - D, 0):dj, nj].mean() if dj > 0 else np.nan
                v.append(f[j] / mj if mj and mj > 0 else 1.0)
            gap = float(np.dot(v, w) / w.sum())
            P[d, n] = alpha * last + (1 - alpha) * M[n] * gap
    return P


def pro_energy(E, alpha=0.5, D=20, K=4):
    """Cammarano et al. 2012 (fixed slots, one-step form): alpha * C_t + (1 - alpha) * E^best_{t+1}, where the
    best day in a pool of the last D days minimises the mean absolute error over the last K slots."""
    days, N = E.shape
    f = flat_history(E)
    P = np.full_like(E, np.nan)
    for d in range(D, days):
        pool = E[d - D:d]
        for n in range(N):
            t = d * N + n
            idx = [(t - k) % N for k in range(K, 0, -1)]
            cur = np.array([f[t - k] for k in range(K, 0, -1)])
            mae = np.abs(pool[:, idx] - cur).mean(axis=1)
            best = pool[int(np.argmin(mae))]
            P[d, n] = alpha * f[t - 1] + (1 - alpha) * best[n]
    return P


def oracle(E):
    """Perfect prediction (upper reference for the managers)."""
    return E.copy()


PREDICTORS = {"last": persistence_last, "yesterday": persistence_yesterday, "ewma": ewma,
              "wcma": wcma, "pro_energy": pro_energy, "oracle": oracle}
