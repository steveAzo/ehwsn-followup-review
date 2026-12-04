"""Seasonal-class managers: LT-ENO (Buchli et al., SenSys 2014) and FHC (Ahmed et al., ACM TECS 2019).

Both use an astronomical long-term estimate: daily clear-sky horizontal irradiation at the site's latitude
(Haurwitz clear-sky model, integrated per minute) times an environmental factor Omega fitted on a calibration
year (ratio of measured to clear-sky totals), conditioned to the node's panel scale.

LTENO: once per day, Buchli Algorithm 1 (read in full): alpha = sum E_real / sum E_in over the last W = 63 days;
  E_in_hat = alpha * eta_cc * E_in; start from the design-time intersections d0, d1, d2 of E_in with the design
  consumption and move them one day at a time while deficit <= surplus <= B_nom; then
  DC(d+1) = (min(B, surplus) + sum_{d1'..d2'} E_in_hat) / (P_sys * 24 h * (d2' - d1' + 1)).
  Efficiencies matched to the simulator: eta_cc = node.eta (storage loss), eta_out = 1 (direct draw is lossless).
FHC: once per week, Ahmed Algorithm 3: with the measured battery level, solve the optimal use function over the
  next T = 52 weeks for the estimated weekly harvest p_tilde (alpha-scaled over W = 52 weeks), ending at the
  periodic-optimal battery level b*(t + T) (Algorithm 2), and apply the first week's use. Solved as linear programs
  (max-min, then maximal total at that minimum), which gives the same unique optimum (Theorem 4.1).
  Variants for the paper's winter scaling (Fig. 6, digitised piecewise linear through weeks 0, 10, 42, 52 at
  0.8, 0.6, 1.0, 0.8; northern hemisphere): scale="none"; "fig6_estimate" (text: the estimator is scaled);
  "fig6_use" (caption: the use function is scaled); "calib" (one constant factor chosen on the calibration year
  only, the smallest reduction with no failure there; our test-free version of the authors' idea).
"""
import numpy as np
from scipy.optimize import linprog

LAT = {"BMS": 39.742, "UNLV": 36.107}


def clear_sky_daily(lat_deg, ndays=366):
    """Daily clear-sky horizontal irradiation (J/m^2) by day of year 1..ndays, Haurwitz model."""
    lat = np.radians(lat_deg)
    out = np.zeros(ndays + 1)
    hours = np.arange(0, 24, 1 / 60)
    for doy in range(1, ndays + 1):
        decl = np.radians(23.45) * np.sin(2 * np.pi * (284 + doy) / 365)
        ha = np.radians(15 * (hours - 12))
        cz = np.sin(lat) * np.sin(decl) + np.cos(lat) * np.cos(decl) * np.cos(ha)
        ghi = np.where(cz > 0, 1098 * cz * np.exp(-0.057 / np.maximum(cz, 1e-6)), 0.0)
        out[doy] = ghi.sum() * 60
    return out


def fig6_scale(week):
    return float(np.interp(week % 52, [0, 10, 42, 52], [0.8, 0.6, 1.0, 0.8]))


class LTENO:
    def __init__(self, node, ein_by_doy, doys, hist_real, hist_doy, design_dc, W=63, slots_per_day=48):
        self.n, self.ein, self.doys, self.W, self.N = node, ein_by_doy, doys, W, slots_per_day
        self.real = list(hist_real)  # daily harvest history (J), from the calibration year
        self.rdoy = list(hist_doy)
        self.design_out = design_dc * node.Pc * 86400
        self.dc = design_dc
        self.today = 0.0

    def _ein(self, doy):
        return self.ein[((int(doy) - 1) % 365) + 1]

    def start(self, d, pred_day):
        n, eta = self.n, self.n.eta
        if d > 0:
            self.real.append(self.today)
            self.rdoy.append(self.doys[d - 1])
        self.today = 0.0
        w = min(self.W, len(self.real))
        alpha = sum(self.real[-w:]) / max(sum(self._ein(x) for x in self.rdoy[-w:]), 1e-12)
        doy0 = self.doys[d]
        H = 730
        e_hat = np.array([alpha * eta * self._ein(doy0 + k) for k in range(H)])
        e_des = np.array([eta * self._ein(doy0 + k) for k in range(H)])
        below = e_des < self.design_out
        # design-time intersections relative to today: d1 = next start of deficit, d2 = its end, d0 = start of the
        # surplus period before d1 (or today)
        d1 = next((k for k in range(1, H) if below[k] and not below[k - 1]), None)
        if d1 is None or not below.any() or below.all():
            self.dc = float(np.clip(e_hat.mean() / (n.Pc * 86400), n.d_min, 1.0))
            return
        d2 = next((k for k in range(d1 + 1, H) if not below[k]), H - 1) - 1
        d0 = max((k for k in range(0, d1) if below[k - 1] and not below[k]) if d1 > 1 else [0], default=0)
        if below[0]:  # already inside a deficit period: it started before today
            d0, d1, d2 = 0, 0, next((k for k in range(1, H) if not below[k]), H - 1) - 1
        Bnom = n.cap_J

        def calc(a, b, c):
            surplus = e_hat[a:b + 1].sum() - e_hat[b] * (b - a + 1)
            deficit = e_hat[b] * (c - b + 1) - e_hat[b:c + 1].sum()
            return surplus, deficit

        s, df = calc(d0, d1, d2)
        prev = (d0, d1, d2)
        for _ in range(400):
            if not (df <= s and s <= Bnom):
                break
            prev = (d0, d1, d2)
            if alpha < 1:
                d0, d1, d2 = d0 + 1, d1 - 1, d2 + 1
            else:
                d0, d1, d2 = d0 - 1, d1 + 1, d2 - 1
            if d0 < 0 or d1 <= d0 or d2 <= d1 or d2 >= H:
                d0, d1, d2 = prev
                break
            s, df = calc(d0, d1, d2)
            if s < df:
                d0, d1, d2 = prev
                s, df = calc(d0, d1, d2)
                break
        energy = min(n.cap_J, max(s, 0.0)) + e_hat[d1:d2 + 1].sum()
        self.dc = float(np.clip(energy / (n.Pc * 86400 * (d2 - d1 + 1)), n.d_min, 1.0))

    def duty(self, i, soc):
        return self.dc

    def observe(self, i, h):
        self.today += h


def _weekly_lp(p, b0, bT, B, objective="lexi"):
    """Loss-free weekly model (Ahmed Eq. 1, waste allowed): b[t+1] <= b[t] + p[t] - u[t], 0 <= b <= B.
    Lexicographic: maximise min u, then total u at that minimum. Returns u (array)."""
    T = len(p)
    # variables: u[0..T-1], b[1..T], z
    nv = 2 * T + 1
    A, rhs = [], []
    for t in range(T):  # b[t+1] - b[t] + u[t] <= p[t]
        row = np.zeros(nv)
        row[T + t] = 1
        row[t] = 1
        if t > 0:
            row[T + t - 1] = -1
        A.append(row)
        rhs.append(p[t] + (b0 if t == 0 else 0))
    for t in range(T):  # z - u[t] <= 0
        row = np.zeros(nv)
        row[2 * T] = 1
        row[t] = -1
        A.append(row)
        rhs.append(0)
    bounds = [(0, None)] * T + [(0, B)] * T + [(0, None)]
    bounds[2 * T - 1] = (min(bT, B), B)  # end-of-horizon battery target
    c = np.zeros(nv)
    c[2 * T] = -1
    r = linprog(c, A_ub=np.array(A), b_ub=np.array(rhs), bounds=bounds, method="highs")
    if r.status != 0:
        bounds[2 * T - 1] = (0, B)
        r = linprog(c, A_ub=np.array(A), b_ub=np.array(rhs), bounds=bounds, method="highs")
    zmin = r.x[2 * T]
    bounds[2 * T] = (zmin * (1 - 1e-9), None)
    c2 = np.zeros(nv)
    c2[:T] = -1
    r2 = linprog(c2, A_ub=np.array(A), b_ub=np.array(rhs), bounds=bounds, method="highs")
    return (r2.x if r2.status == 0 else r.x)[:T]


def periodic_battery(p, B):
    """Ahmed Algorithm 2 as an LP: periodic optimum with b(0) = b(P); returns b at each week start."""
    P = len(p)
    nv = 2 * P + 1
    A, rhs = [], []
    for t in range(P):  # b[t+1 mod P] - b[t] + u[t] <= p[t]; variables u[0..P-1], b[0..P-1], z
        row = np.zeros(nv)
        row[P + (t + 1) % P] = 1
        row[P + t] -= 1
        row[t] = 1
        A.append(row)
        rhs.append(p[t])
    for t in range(P):
        row = np.zeros(nv)
        row[2 * P] = 1
        row[t] = -1
        A.append(row)
        rhs.append(0)
    bounds = [(0, None)] * P + [(0, B)] * P + [(0, None)]
    c = np.zeros(nv)
    c[2 * P] = -1
    r = linprog(c, A_ub=np.array(A), b_ub=np.array(rhs), bounds=bounds, method="highs")
    return r.x[P:2 * P]


class FHC:
    def __init__(self, node, ein_by_doy, doys, hist_real, hist_doy, scale="none", calib_factor=1.0, W=52, T=52):
        self.n, self.ein, self.doys, self.scale, self.cf, self.W, self.T = node, ein_by_doy, doys, scale, calib_factor, W, T
        self.real_days = list(hist_real)
        self.real_doy = list(hist_doy)
        self.today = 0.0
        self.dc = 0.4
        self.week_start = True
        eta = node.eta
        self.week_est = lambda doy0, k: eta * sum(self._ein(doy0 + 7 * k + j) for j in range(7))
        base = np.array([self.week_est(1, k) for k in range(52)])
        self.bstar = periodic_battery(base, node.cap_J)  # unscaled periodic battery profile by week of year

    def _ein(self, doy):
        return self.ein[((int(doy) - 1) % 365) + 1]

    def start(self, d, pred_day):
        n = self.n
        if d > 0:
            self.real_days.append(self.today)
            self.real_doy.append(self.doys[d - 1])
        self.today = 0.0
        if d % 7:
            return
        self.pending = True  # re-plan at the first slot of the week, when the battery level is known
        self.doy0 = self.doys[d]

    def duty(self, i, soc):
        if getattr(self, "pending", False):
            self.pending = False
            n = self.n
            doy0 = self.doy0
            w = min(self.W * 7, len(self.real_days))
            alpha = sum(self.real_days[-w:]) / max(sum(self._ein(x) for x in self.real_doy[-w:]), 1e-12)
            wk = int(((doy0 - 1) % 365) // 7)
            p = np.array([alpha * self.week_est(doy0, k) for k in range(self.T)])
            if self.scale == "fig6_estimate":
                p = p * np.array([fig6_scale(wk + k) for k in range(self.T)])
            elif self.scale == "calib":
                p = p * self.cf
            bT = self.bstar[(wk + self.T) % 52] * alpha
            u = _weekly_lp(p, soc * n.cap_J, bT, n.cap_J)
            use = u[0] * (fig6_scale(wk) if self.scale == "fig6_use" else 1.0)
            self.dc = float(np.clip(use / (n.Pc * 7 * 86400), n.d_min, 1.0))
        return self.dc

    def observe(self, i, h):
        self.today += h
