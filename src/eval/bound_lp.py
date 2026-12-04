"""Clairvoyant upper bound for the node model of sim2.py, solved exactly as a linear program (HiGHS).

Same energy model as sim2.run (Kansal Eq. 29 with finite capacity and leakage), with the harvest known in advance:
  B[i+1] <= L * (B[i] - D[i]*[PcT - h[i]]+ + eta*h[i]*(1 - D[i]) + eta*D[i]*[h[i] - PcT]+)
  B[i+1] <= L * cap,   B[i+1] >= 0,   B[0] = soc0 * cap,   d_lo <= D[i] <= d_max
The inequality on B[i+1] allows energy to be wasted (as when the store is full). Because B[i+1] >= 0, every
planned draw is feasible, so the schedule has no downtime. Objectives: 'mean' maximises total duty cycle; 'maxmin'
maximises the smallest duty cycle in any slot (the criterion of Ahmed et al. 2019), then reports its mean.
No manager can exceed the 'mean' bound under this model; it is a certified ceiling for the comparison.
"""
import numpy as np
import scipy.sparse as sp
from scipy.optimize import linprog


def solve(node, h, objective="mean", soc0=0.5, d_lo=0.0):
    """h: 1-D harvest per slot (J). Returns dict with duty array, mean duty, min duty, solver status."""
    n = len(h)
    PcT, eta = node.full_slot_J, node.eta
    L = (1 - node.leak_per_h) ** (node.T_s / 3600)
    a = eta * h  # stored if fully asleep
    k = np.where(h < PcT, -(PcT - h) - eta * h, eta * (h - PcT) - eta * h)  # change of flow per unit duty
    # variables: D[0..n-1], B[1..n], (z for maxmin)
    nz = 1 if objective == "maxmin" else 0
    nv = 2 * n + nz
    iD, iB = np.arange(n), n + np.arange(n)
    rows, cols, vals = [], [], []
    # B[i+1] - L*k[i]*D[i] - L*B[i] <= L*a[i]   (B[0] is a constant)
    for i in range(n):
        rows += [i, i]
        cols += [iB[i], iD[i]]
        vals += [1.0, -L * k[i]]
        if i > 0:
            rows.append(i)
            cols.append(iB[i - 1])
            vals.append(-L)
    b_ub = L * a.copy()
    b_ub[0] += L * soc0 * node.cap_J
    A = sp.csr_matrix((vals, (rows, cols)), shape=(n, nv))
    if objective == "maxmin":  # z - D[i] <= 0
        Z = sp.csr_matrix((np.r_[np.ones(n), -np.ones(n)], (np.r_[np.arange(n), np.arange(n)], np.r_[np.full(n, 2 * n), iD])), shape=(n, nv))
        A = sp.vstack([A, Z])
        b_ub = np.r_[b_ub, np.zeros(n)]
    bounds = [(d_lo, node.d_max)] * n + [(0.0, L * node.cap_J)] * n + [(0.0, node.d_max)] * nz
    c = np.zeros(nv)
    if objective == "mean":
        c[iD] = -1.0
    else:
        c[2 * n] = -1.0
    r = linprog(c, A_ub=A, b_ub=b_ub, bounds=bounds, method="highs")
    if r.status != 0:
        return {"status": r.message, "duty_mean": np.nan, "duty_min": np.nan, "D": None}
    D = r.x[iD]
    return {"status": "ok", "duty_mean": float(D.mean()), "duty_min": float(D.min()), "D": D}


class Fixed:
    """Replays a precomputed schedule through sim2.run (consistency check of the bound)."""

    def __init__(self, D, N):
        self.D, self.N, self.d = D, N, 0

    def start(self, d, pred_day):
        self.d = d

    def duty(self, i, soc):
        return self.D[self.d * self.N + i]

    def observe(self, i, h):
        pass
