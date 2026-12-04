"""Slot-level simulation of one energy-harvesting node: harvester trace, energy store, load, and an energy manager.

Model (per slot of length dt hours):
  harvested energy h[t] (J) comes from the trace;
  the manager picks a duty cycle u in [u_min, 1]; demand = (P_sleep + u * (P_active - P_sleep)) * dt;
  the store is charged with eta_in * h and discharged with demand / eta_out, capped at capacity, minus leakage;
  if the store cannot cover the demand, the node is down for that slot (counted as downtime) and draws nothing.
Outputs: downtime share, mean duty cycle among up slots, wasted (overflow) share of harvested energy, and the
5th-percentile duty cycle (how bad the worst slots are).
Managers see only past harvest, the current store level, and the predictor's forecast.
"""
from dataclasses import dataclass

import numpy as np


@dataclass
class Node:
    P_active: float = 0.050  # W, MCU + radio active
    P_sleep: float = 50e-6  # W
    u_min: float = 0.01  # minimum useful duty cycle
    cap_h: float = 24.0  # storage capacity in hours of full-load operation
    eta_in: float = 0.9
    eta_out: float = 0.95
    leak_per_h: float = 0.0  # fraction of stored energy lost per hour
    dt_h: float = 0.5

    @property
    def cap_J(self):
        return self.cap_h * 3600 * self.P_active

    def demand(self, u):
        return (self.P_sleep + u * (self.P_active - self.P_sleep)) * self.dt_h * 3600


def reactive(node, soc, **_):
    """Duty cycle proportional to state of charge between 20% and 80% (no prediction)."""
    return float(np.clip((soc - 0.2) / 0.6, 0, 1))


def predictive(node, soc, pred_next, target=0.5, horizon_h=24.0, **_):
    """Harvest-following energy-neutral budget: spend the predicted harvest of the next slot, plus a correction that
    moves the store toward the target level over the horizon. Uses only the one-step forecast, so no future
    information leaks in (a day-ahead variant needs multi-step predictors)."""
    slots = horizon_h / node.dt_h
    budget = node.eta_in * pred_next + (soc - target) * node.cap_J / slots
    return float(np.clip((budget / (node.dt_h * 3600) - node.P_sleep) / (node.P_active - node.P_sleep), 0, 1))


def simulate(node, h, pred, manager, soc0=0.5):
    """h, pred: flat arrays (one value per slot, J). pred[t] forecasts h[t] made at the end of slot t-1."""
    n = len(h)
    E = soc0 * node.cap_J
    leak = (1 - node.leak_per_h) ** node.dt_h
    down = wasted = 0.0
    duties = []
    for t in range(n):
        p = pred[t] if np.isfinite(pred[t]) else h[t - 1] if t else 0.0
        u = max(manager(node, E / node.cap_J, pred_next=max(p, 0.0)), node.u_min)
        need = node.demand(u) / node.eta_out
        E += node.eta_in * h[t]
        if E >= need:
            E -= need
            duties.append(u)
        else:
            down += 1
            duties.append(0.0)
        if E > node.cap_J:
            wasted += (E - node.cap_J) / node.eta_in
            E = node.cap_J
        E *= leak
    duties = np.array(duties)
    up = duties[duties > 0]
    return {"downtime": down / n, "duty_mean": float(up.mean()) if len(up) else 0.0,
            "duty_p5": float(np.percentile(duties, 5)), "wasted": wasted / max(h.sum(), 1e-12)}


MANAGERS = {"reactive": reactive, "predictive": predictive}
