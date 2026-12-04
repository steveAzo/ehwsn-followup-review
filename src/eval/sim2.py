"""Node simulator (version 2) with the energy-flow model of Kansal et al. 2007, plus finite capacity and leakage.

Per slot i of length T, with harvested power Ps (as energy h = Ps*T), load power Pc when active, duty cycle D:
  B(i+1) = B(i) - T*D*[Pc - Ps]+ + eta*T*Ps*(1 - D) + eta*T*D*[Ps - Pc]+   (Kansal Eq. 29)
i.e. harvested energy is used directly while the node is active; only the surplus is stored, with loss eta.
Additions (Kansal assumes an unbounded, leak-free battery): the store is capped at capacity (excess is wasted)
and loses a fraction of its content per hour. If the store cannot supply the slot's draw, the node is down
for the slot (no load served, harvest still stored). Sleep power is neglected, as in Kansal.

Managers are objects with:
  start(day, pred_day)  called at the start of each day with the day-ahead prediction (energy per slot, J)
  duty(i, soc)          duty cycle for slot i of the current day
  observe(i, h_actual)  called after slot i with the actual harvested energy
"""
from dataclasses import dataclass

import numpy as np


@dataclass
class Node2:
    Pc: float = 0.050  # W active load
    T_s: float = 1800.0  # slot length, s
    cap_h: float = 24.0  # store capacity in hours of full-load operation
    eta: float = 0.8  # storage efficiency (Kansal's eta)
    leak_per_h: float = 0.0
    d_min: float = 0.01
    d_max: float = 1.0

    @property
    def cap_J(self):
        return self.cap_h * 3600 * self.Pc

    @property
    def full_slot_J(self):
        return self.Pc * self.T_s


def run(node, H, pred_day, manager, soc0=0.5):
    """H: (days x N) actual harvest per slot (J). pred_day: (days x N) day-ahead predictions made before each day."""
    days, N = H.shape
    B = soc0 * node.cap_J
    leak = (1 - node.leak_per_h) ** (node.T_s / 3600)
    down = wasted = 0
    duties = np.zeros((days, N))
    PcT = node.full_slot_J
    for d in range(days):
        manager.start(d, pred_day[d])
        for i in range(N):
            D = float(np.clip(manager.duty(i, B / node.cap_J), node.d_min, node.d_max))
            h = H[d, i]
            draw = D * max(PcT - h, 0.0)
            store = node.eta * (h * (1 - D) + D * max(h - PcT, 0.0))
            if B + store >= draw - 1e-6:  # 1 uJ numerical tolerance
                B = B - draw + store
                duties[d, i] = D
            else:  # brown-out: node off, harvest stored
                B += node.eta * h
                down += 1
            if B > node.cap_J:
                wasted += (B - node.cap_J) / node.eta
                B = node.cap_J
            B *= leak
            manager.observe(i, h)
    n = days * N
    up = duties[duties > 0]
    return {"downtime": down / n, "duty_mean": float(duties.mean()), "duty_up_mean": float(up.mean()) if len(up) else 0.0,
            "duty_p5": float(np.percentile(duties, 5)), "duty_day_min": float(duties.mean(axis=1).min()),
            "wasted": wasted / max(H.sum(), 1e-12), "soc_end": B / node.cap_J}


class Reactive:
    """No prediction: duty cycle proportional to state of charge between 20% and 80%."""

    def __init__(self, node):
        self.node = node

    def start(self, d, pred_day):
        pass

    def duty(self, i, soc):
        return float(np.clip((soc - 0.2) / 0.6, 0, 1))

    def observe(self, i, h):
        pass


class Kansal:
    """Kansal et al. 2007, Sections 4.2-4.3: day-window energy-neutral allocation (Eqs. 38-41, Cases I-II) on the
    day-ahead prediction, then Algorithm 1 adaptation after every slot. X follows the text's convention
    (positive when more energy arrives than predicted); the printed equation has the opposite sign."""

    def __init__(self, node, follow_text=False):
        self.n = node
        self.follow_text = follow_text  # Algorithm 1 sorts by predicted energy; the text says "lowest energy cost first"

    def _cost(self, j, delta):  # R(j, delta): energy needed to change D(j) by delta
        PcT, eta, p = self.n.full_slot_J, self.n.eta, self.P[j]
        return PcT * delta if p > PcT else delta * (PcT / eta + p * (1 - 1 / eta))

    def start(self, d, pred_day):
        n, PcT, eta = self.n, self.n.full_slot_J, self.n.eta
        self.P = np.maximum(np.nan_to_num(pred_day, nan=0.0), 0.0)
        N = len(self.P)
        sun = self.P >= PcT
        self.D = np.where(sun, n.d_max, n.d_min).astype(float)
        coef = np.where(sun, PcT, PcT / eta + self.P * (1 - 1 / eta))
        R = self.P.sum() - float((coef * self.D).sum())
        if R > 0:  # Case I: raise dark slots, cheapest first
            for j in np.argsort(np.where(sun, np.inf, coef)):
                if sun[j] or R <= 0:
                    break
                need = coef[j] * (n.d_max - self.D[j])
                if need <= R:
                    self.D[j] = n.d_max
                    R -= need
                else:
                    self.D[j] += R / coef[j]
                    R = 0
        elif R < 0 and sun.any():  # Case II: lower sun slots uniformly
            delta = -R / (sun.sum() * PcT)
            self.D[sun] = np.maximum(n.d_max - delta, n.d_min)
        self.N = N

    def duty(self, i, soc):
        return self.D[i]

    def observe(self, i, h):
        n, PcT, eta = self.n, self.n.full_slot_J, self.n.eta
        diff = h - self.P[i]
        X = diff if h > PcT else diff - self.D[i] * diff * (1 - 1 / eta)
        future = [j for j in range(i + 1, self.N)]
        if X > 0:
            for j in sorted(future, key=(lambda j: self._cost(j, 1.0)) if self.follow_text else (lambda j: self.P[j])):  # listing: ascending P (line 3); text: cheapest first
                if X <= 0:
                    break
                r = self._cost(j, n.d_max - self.D[j])
                if r < X:
                    self.D[j] = n.d_max
                    X -= r
                else:
                    self.D[j] += X / self._cost(j, 1.0)
                    X = 0
        elif X < 0:
            for j in sorted(future, key=(lambda j: -self._cost(j, 1.0)) if self.follow_text else (lambda j: -self.P[j])):  # listing: descending P (line 18); text: costliest first
                if X >= 0:
                    break
                if self.D[j] <= n.d_min:
                    continue
                r = self._cost(j, n.d_min - self.D[j])  # negative
                if r > X:
                    self.D[j] = n.d_min
                    X -= r
                else:
                    self.D[j] += X / self._cost(j, 1.0)
                    X = 0
        self.D = np.clip(self.D, n.d_min, n.d_max)


class LQTracker:
    """Vigorito, Ganesan, Barto 2007 (ENO-Max / LQ-Tracker), Fig. 1 pseudocode read from the PDF page image:
    theta <- (2, -1, 1); each step: B <- battery level in [0, 1];
    theta <- theta + mu / (phi'phi) * phi * (B - phi'theta);
    u <- sigma[(B* - theta0 * B + theta2 * B*) / theta1];  phi <- (B, u, -B*);
    ubar <- ubar + alpha (u - ubar);  rho <- beta u + (1 - beta) ubar.
    Paper settings: mu 0.001, B* 0.65, initial duty 0.2, sigma's lower bound 0.01 (their Pmin), 1-minute steps.
    Deviation (as in Buchli 2014 and Ahmed 2019, who ran it hourly): run once per simulator slot, with alpha = 1/48
    (one day of 30-minute slots, matching Ahmed's 1/24 for hourly steps) and beta 0.25 (Ahmed's value)."""

    def __init__(self, node, mu=0.001, B_star=0.65, alpha=1 / 48, beta=0.25, u0=0.2):
        self.n, self.mu, self.Bs, self.al, self.be = node, mu, B_star, alpha, beta
        self.th = np.array([2.0, -1.0, 1.0])
        self.u = self.ubar = u0
        self.phi = None

    def start(self, d, pred_day):
        pass

    def duty(self, i, soc):
        B = soc
        if self.phi is None:
            self.phi = np.array([B, self.u, -self.Bs])
        else:
            f = self.phi
            self.th = self.th + self.mu / float(f @ f) * f * (B - float(f @ self.th))
        th1 = self.th[1] if abs(self.th[1]) > 1e-9 else -1e-9
        self.u = float(np.clip((self.Bs - self.th[0] * B + self.th[2] * self.Bs) / th1, self.n.d_min, 1.0))
        self.phi = np.array([B, self.u, -self.Bs])
        self.ubar = self.ubar + self.al * (self.u - self.ubar)
        return self.be * self.u + (1 - self.be) * self.ubar

    def observe(self, i, h):
        pass


class RLMan:
    """Aoudia et al. 2018 (IEEE TGCN), Algorithm 1, read from the PDF page image. Actor-critic with linear
    value function V = theta*phi and Gaussian policy chi ~ N(psi*phi, sigma), phi = normalised residual energy,
    reward R = phi * chi (Eqs. 11-12). Units as in the paper: packet rate chi in Hz on [X_min, X_max] = [1/300, 5];
    duty cycle = chi / X_max (floored at the node's d_min). Table I: alpha 0.1, beta 0.01, sigma 0.1, gamma 0.9,
    lambda 0.9; slot T = 60 s in the paper (deviation: one step per simulator slot).
    Ambiguities (both readings available): line 4 adds phi[k] to the eligibility trace as printed (td="printed");
    standard TD(lambda) adds phi[k-1] (td="standard"). Line 7's undefined f[k-1] is read as the previous action.
    "Clamp mu" (line 8) has three readings: clamp="mean" clamps only the sampled mean (R1); clamp="update" also
    uses the clamped mean in the actor update (R2); clamp="psi" clamps psi to [X_min, X_max] (R3). Under R1 psi
    diverges at the paper's 60 s step on solar traces (positive feedback once psi*phi exceeds X_max). The initial psi is not given (psi0, default 2.5 Hz,
    so that mu equals half of X_max at a full store)."""

    def __init__(self, node, alpha=0.1, beta=0.01, sigma=0.1, gamma=0.9, lam=0.9, Xmin=1 / 300, Xmax=5.0,
                 psi0=2.5, td="printed", clamp="mean", seed=1):
        self.n, self.a, self.b, self.sg, self.g, self.l = node, alpha, beta, sigma, gamma, lam
        self.Xmin, self.Xmax, self.td, self.clamp = Xmin, Xmax, td, clamp
        self.theta, self.psi, self.nu = 0.0, psi0, 0.0
        self.phi_prev = self.chi_prev = None
        self.rng = np.random.default_rng(seed)

    def start(self, d, pred_day):
        pass

    def duty(self, i, soc):
        phi = float(np.clip(soc, 0.0, 1.0))
        if self.phi_prev is not None:
            R = phi * self.chi_prev
            delta = R + self.g * self.theta * phi - self.theta * self.phi_prev
            self.nu = self.g * self.l * self.nu + (phi if self.td == "printed" else self.phi_prev)
            self.theta += self.a * delta * self.nu
            mu_prev = self.psi * self.phi_prev
            if self.clamp == "update":  # reading R2: the update uses the clamped mean
                mu_prev = float(np.clip(mu_prev, self.Xmin, self.Xmax))
            self.psi += self.b * delta * (self.chi_prev - mu_prev) / self.sg ** 2 * self.phi_prev
            if self.clamp == "psi":  # reading R3: clamp psi so that mu = psi*phi stays in range
                self.psi = float(np.clip(self.psi, self.Xmin, self.Xmax))
        mu = float(np.clip(self.psi * phi, self.Xmin, self.Xmax))
        chi = float(np.clip(self.rng.normal(mu, self.sg), self.Xmin, self.Xmax))
        self.phi_prev, self.chi_prev = phi, chi
        return chi / self.Xmax

    def observe(self, i, h):
        pass


MANAGERS2 = {"reactive": Reactive, "lqtracker": LQTracker, "rlman": lambda n: RLMan(n, clamp="psi"), "rlman_r1": lambda n: RLMan(n, clamp="mean"), "rlman_r2": lambda n: RLMan(n, clamp="update"), "kansal": Kansal, "kansal_text": lambda n: Kansal(n, follow_text=True)}
