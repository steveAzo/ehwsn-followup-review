"""Post-2018 learning predictors for Part II: random forest, gradient-boosted trees (LightGBM), small feed-forward net.

Two forms, both causal (features use only data available at prediction time):
  one-step:  predict E[d, n] at the end of slot n-1 (same interface as predictors.py);
  day-ahead: predict the whole of day d at the end of day d-1 (for the Kansal manager).
Training uses the first year of the trace only (rows flagged by `train`); predictions are made for all rows.
Neural network: sklearn MLPRegressor (64, 32), standardised inputs, early stopping. An LSTM would need PyTorch,
which is not installed; the feed-forward net with lagged inputs is the common lightweight alternative.
"""
import numpy as np
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 20261124


def _cyc(x, period):
    return np.sin(2 * np.pi * x / period), np.cos(2 * np.pi * x / period)


def features_onestep(E, doy):
    """Rows for every (d, n) with d >= 7. Columns: last 6 slots, same slot on days d-1, d-2, d-3, d-7,
    4-day mean of slot n, GAP-like ratio of the last 3 slots to their 4-day means, slot and day-of-year phases."""
    days, N = E.shape
    f = E.reshape(-1)
    M4 = np.full_like(E, np.nan)
    for d in range(4, days):
        M4[d] = E[d - 4:d].mean(axis=0)
    m4f = M4.reshape(-1)
    X, idx = [], []
    for d in range(7, days):
        s1, c1 = _cyc(np.arange(N), N)
        s2, c2 = _cyc(doy[d], 365.25)
        for n in range(N):
            t = d * N + n
            lags = f[t - 6:t][::-1]
            ratio = np.mean([f[t - k] / m4f[t - k] if m4f[t - k] > 0 else 1.0 for k in (1, 2, 3)])
            X.append(np.r_[lags, E[d - 1, n], E[d - 2, n], E[d - 3, n], E[d - 7, n], M4[d, n], ratio, s1[n], c1[n], s2, c2])
            idx.append((d, n))
    return np.array(X), idx


def features_dayahead(E, doy):
    days, N = E.shape
    tot = E.sum(axis=1)
    X, idx = [], []
    s1, c1 = _cyc(np.arange(N), N)
    for d in range(7, days):
        s2, c2 = _cyc(doy[d], 365.25)
        m4 = E[d - 4:d].mean(axis=0)
        for n in range(N):
            X.append([E[d - 1, n], E[d - 2, n], E[d - 3, n], E[d - 7, n], m4[n], tot[d - 1], tot[d - 2], tot[d - 4:d].mean(),
                      s1[n], c1[n], s2, c2])
            idx.append((d, n))
    return np.array(X), idx


def models():
    return {
        "rf": RandomForestRegressor(n_estimators=150, max_depth=14, min_samples_leaf=5, n_jobs=1, random_state=SEED),
        "gbt": LGBMRegressor(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=20, random_state=SEED, verbose=-1),
        "mlp": make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 32), early_stopping=True, max_iter=300, random_state=SEED)),
    }


def fit_predict(E, doy, train_days, form="onestep"):
    """Returns {name: P} with P shaped like E (NaN where no prediction). train_days: boolean array over days."""
    X, idx = (features_onestep if form == "onestep" else features_dayahead)(E, doy)
    dd = np.array([i[0] for i in idx])
    nn = np.array([i[1] for i in idx])
    y = E[dd, nn]
    tr = train_days[dd]
    scale = float(E.max()) or 1.0  # energy features and target are divided by this for every model (trees are scale-free)
    Xs = X.copy()
    energy_cols = list(range(11)) if form == "onestep" else list(range(8))  # ratio (col 11) and phases are dimensionless
    Xs[:, energy_cols] = Xs[:, energy_cols] / scale
    out = {}
    for name, m in models().items():
        m.fit(Xs[tr], y[tr] / scale)
        P = np.full_like(E, np.nan)
        P[dd, nn] = np.maximum(m.predict(Xs) * scale, 0.0)
        out[name] = P
    return out
