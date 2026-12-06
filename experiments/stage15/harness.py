"""Stage 15 experiment harness.

An *independent* re-implementation of the champion's Dixon-Coles objective
with analytic gradients, used for (a) cross-checking the champion's fit and
(b) running controlled experiments fast enough on a 2-CPU machine.

Nothing here imports or modifies ``alea_predictor_v2_4_1.py`` at runtime
except ``crosscheck_against_champion`` which calls the frozen module
read-only.  The champion's file and hash are never touched.

Protocol mirrored from ``scripts/run_stage9_mle_backtest.py``:
weekly folds (step 7 days), training = every match dated strictly before the
fold start, decay origin = latest training match date, penalty
``reg * (sum att_c^2 + sum (def - mean def)^2)``, league-average prior for a
team with no training rows.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data" / "alea_openfootball.sqlite"
ODDS_DIR = ROOT / "data" / "private" / "odds"
SEASON_FILES = {"2019-20": "1920", "2020-21": "2021", "2021-22": "2122", "2022-23": "2223",
                "2023-24": "2324", "2024-25": "2425", "2025-26": "2526", "2026-27": "2627"}
MAXG = 15

# ---------------------------------------------------------------- data

def load_results() -> pd.DataFrame:
    """Results exactly as the Stage 9 run sees them (via the store snapshot)."""
    import sys
    sys.path.insert(0, str(ROOT))
    from datetime import datetime, timezone
    from stages.stage1.data_store import PersistentDataStore
    cutoff = datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
    with PersistentDataStore(str(DB)) as store:
        fp = store.fingerprint()
        data = store.snapshot(cutoff).to_results_frame()
    data["Date"] = pd.to_datetime(data["Date"])
    data["FTHG"] = data["FTHG"].astype(int)
    data["FTAG"] = data["FTAG"].astype(int)
    data = data.sort_values(["Date", "HomeTeam"]).reset_index(drop=True)
    data.attrs["store_fingerprint"] = fp
    return data


_FD_NAMES = {
    "Man United": "manchester united", "Man City": "manchester city", "Nott'm Forest": "nottingham forest",
    "Newcastle": "newcastle united", "Wolves": "wolverhampton wanderers", "Tottenham": "tottenham hotspur",
    "West Ham": "west ham united", "Brighton": "brighton and hove albion", "Leicester": "leicester city",
    "Leeds": "leeds united", "Norwich": "norwich city", "Sheffield United": "sheffield united",
    "West Brom": "west bromwich albion", "Luton": "luton town", "Ipswich": "ipswich town",
    "Hull": "hull city", "Coventry": "coventry city", "Bournemouth": "afc bournemouth",
    "Sunderland": "sunderland afc",
}


def _canon(name: str) -> str:
    """Lower-case canonical key for joining two sources (join only, never modelling)."""
    s = _FD_NAMES.get(name, name).lower().replace("&", "and")
    for suf in (" fc", " afc"):
        if s.endswith(suf):
            s = s[: -len(suf)]
    if s.startswith("afc "):
        s = s[4:]
    return {"wolves": "wolverhampton wanderers", "wolverhampton": "wolverhampton wanderers", "brighton and hove albion": "brighton and hove albion",
            "tottenham": "tottenham hotspur", "newcastle": "newcastle united",
            "sunderland": "sunderland", "bournemouth": "bournemouth"}.get(s, s)


def load_footballdata(seasons=None) -> pd.DataFrame:
    """Local, git-ignored football-data.co.uk CSVs (personal research use only)."""
    frames = []
    for season, code in SEASON_FILES.items():
        if seasons and season not in seasons:
            continue
        p = ODDS_DIR / f"E0_{code}.csv"
        if not p.exists():
            continue
        f = pd.read_csv(p, encoding="latin-1")
        f = f.dropna(subset=["HomeTeam", "AwayTeam"])
        f["Season"] = season
        f["DateFD"] = pd.to_datetime(f["Date"], dayfirst=True)
        frames.append(f.copy())
    fd = pd.concat(frames, ignore_index=True)
    fd["hk"] = fd["HomeTeam"].map(_canon)
    fd["ak"] = fd["AwayTeam"].map(_canon)
    return fd


def join_odds(results: pd.DataFrame, fd: pd.DataFrame) -> pd.DataFrame:
    r = results.copy()
    r["hk"] = r["HomeTeam"].map(_canon)
    r["ak"] = r["AwayTeam"].map(_canon)
    keep = [c for c in ["Season", "hk", "ak", "DateFD", "Time", "FTHG", "FTAG",
                        "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
                        "PSH", "PSD", "PSA", "PSCH", "PSCD", "PSCA",
                        "AvgH", "AvgD", "AvgA", "AvgCH", "AvgCD", "AvgCA",
                        "MaxH", "MaxD", "MaxA", "HS", "AS", "HST", "AST", "HC", "AC",
                        "HY", "AY", "HR", "AR", "Referee"] if c in fd.columns]
    f = fd[keep].rename(columns={"FTHG": "fd_FTHG", "FTAG": "fd_FTAG"})
    m = r.merge(f, on=["Season", "hk", "ak"], how="left", validate="one_to_one")
    return m


def frame_sha(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(
        df[["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]], index=False).values.tobytes()).hexdigest()


# ---------------------------------------------------------------- model

@dataclass
class Fit:
    teams: list
    att: np.ndarray
    deff: np.ndarray
    home: float
    rho: float
    nll: float
    success: bool
    nit: int
    extra: dict = field(default_factory=dict)

    @property
    def idx(self):
        return {t: i for i, t in enumerate(self.teams)}

    def prior(self):
        return float(np.log(np.mean(np.exp(self.att)))), float(np.log(np.mean(np.exp(self.deff))))


def _log_tau_and_grads(hg, ag, lam, mu, rho):
    lt = np.zeros_like(lam)
    dl = np.zeros_like(lam)   # d log tau / d lam
    dm = np.zeros_like(lam)
    dr = np.zeros_like(lam)
    m00 = (hg == 0) & (ag == 0)
    m01 = (hg == 0) & (ag == 1)
    m10 = (hg == 1) & (ag == 0)
    m11 = (hg == 1) & (ag == 1)
    t = 1 - lam[m00] * mu[m00] * rho
    lt[m00] = np.log(t); dl[m00] = -mu[m00] * rho / t; dm[m00] = -lam[m00] * rho / t; dr[m00] = -lam[m00] * mu[m00] / t
    t = 1 + lam[m01] * rho
    lt[m01] = np.log(t); dl[m01] = rho / t; dr[m01] = lam[m01] / t
    t = 1 + mu[m10] * rho
    lt[m10] = np.log(t); dm[m10] = rho / t; dr[m10] = mu[m10] / t
    t = 1 - rho
    lt[m11] = np.log(t); dr[m11] = -1 / t
    return lt, dl, dm, dr


def fit_dc(train: pd.DataFrame, xi=0.0018, reg=1.0, *, origin=None, weight_norm=False,
           x0=None, home_goals=None, away_goals=None, offsets=None, maxiter=2000) -> Fit:
    """Penalised weighted DC MLE (champion objective, analytic gradient).

    home_goals/away_goals: optional real-valued targets (e.g. shots-blended
    pseudo-goals) — the Poisson kernel is used as a quasi-likelihood.
    offsets: optional (n,2) array of known log-rate offsets for home/away.
    """
    teams = sorted(set(train.HomeTeam) | set(train.AwayTeam))
    n = len(teams)
    ix = {t: i for i, t in enumerate(teams)}
    hi = train.HomeTeam.map(ix).to_numpy()
    ai = train.AwayTeam.map(ix).to_numpy()
    hg_int = train.FTHG.to_numpy()
    ag_int = train.FTAG.to_numpy()
    hg = hg_int.astype(float) if home_goals is None else np.asarray(home_goals, float)
    ag = ag_int.astype(float) if away_goals is None else np.asarray(away_goals, float)
    org = train.Date.max() if origin is None else pd.Timestamp(origin)
    days = (org - train.Date).dt.days.to_numpy(float)
    w = np.exp(-xi * days)
    if weight_norm:
        w = w / w.mean()
    off_h = np.zeros(len(train)) if offsets is None else offsets[:, 0]
    off_a = np.zeros(len(train)) if offsets is None else offsets[:, 1]
    const = np.sum(w * (gammaln(hg + 1) + gammaln(ag + 1)))

    def f(x):
        att = x[:n] - x[:n].mean()
        deff = x[n:2 * n]
        h = x[2 * n]
        rho = x[2 * n + 1]
        ll_ = att[hi] + deff[ai] + h + off_h
        lm_ = att[ai] + deff[hi] + off_a
        lam = np.exp(ll_)
        mu = np.exp(lm_)
        lt, dl, dm, dr = _log_tau_and_grads(hg_int, ag_int, lam, mu, rho)
        if not np.all(np.isfinite(lt)):
            return 1e100, np.zeros_like(x)
        ll = w * (lt + hg * ll_ - lam + ag * lm_ - mu)
        dc_ = deff - deff.mean()
        val = -ll.sum() + const + reg * (np.sum(att ** 2) + np.sum(dc_ ** 2))
        # gradients w.r.t. log-rates
        g_ll = -w * (hg - lam + lam * dl)
        g_lm = -w * (ag - mu + mu * dm)
        g_att = np.bincount(hi, g_ll, n) + np.bincount(ai, g_lm, n) + 2 * reg * att
        g_att = g_att - g_att.mean()          # chain rule through centring
        g_def = np.bincount(ai, g_ll, n) + np.bincount(hi, g_lm, n) + 2 * reg * (dc_ - 0)  # mean term cancels
        g_def = g_def - 2 * reg * 0
        g = np.concatenate([g_att, g_def, [g_ll.sum(), -(w * dr).sum()]])
        return val, g

    if x0 is None:
        x0 = np.zeros(2 * n + 2)
        x0[2 * n] = 0.25
        x0[2 * n + 1] = -0.05
    bounds = [(None, None)] * (2 * n + 1) + [(-0.35, 0.35)]
    res = minimize(f, x0, jac=True, method="L-BFGS-B", bounds=bounds,
                   options={"maxiter": maxiter, "ftol": 1e-13, "gtol": 1e-8})
    att = res.x[:n] - res.x[:n].mean()
    return Fit(teams, att, res.x[n:2 * n].copy(), float(res.x[2 * n]), float(res.x[2 * n + 1]),
               float(res.fun), bool(res.success), int(res.nit), {"x": res.x})


def score_probs(lam, mu, rho, maxg=MAXG):
    """(k, maxg+1, maxg+1) DC score matrices (vectorised)."""
    lam = np.atleast_1d(lam); mu = np.atleast_1d(mu)
    g = np.arange(maxg + 1)
    ph = np.exp(-lam[:, None] + g[None, :] * np.log(lam[:, None]) - gammaln(g + 1)[None, :])
    pa = np.exp(-mu[:, None] + g[None, :] * np.log(mu[:, None]) - gammaln(g + 1)[None, :])
    P = ph[:, :, None] * pa[:, None, :]
    rho = np.broadcast_to(rho, lam.shape)
    P[:, 0, 0] *= 1 - lam * mu * rho
    P[:, 0, 1] *= 1 + lam * rho
    P[:, 1, 0] *= 1 + mu * rho
    P[:, 1, 1] *= 1 - rho
    return P


def outcome_probs(P):
    home = np.tril(np.ones(P.shape[1:]), -1)
    draw = np.eye(P.shape[1])
    out = np.stack([(P * home).sum((1, 2)), (P * draw).sum((1, 2)), (P * home.T).sum((1, 2))], 1)
    return out / out.sum(1, keepdims=True)


def rates(fit: Fit, homes, aways, off=None):
    ap, dp = fit.prior()
    ix = fit.idx
    a_h = np.array([fit.att[ix[t]] if t in ix else ap for t in homes])
    d_h = np.array([fit.deff[ix[t]] if t in ix else dp for t in homes])
    a_a = np.array([fit.att[ix[t]] if t in ix else ap for t in aways])
    d_a = np.array([fit.deff[ix[t]] if t in ix else dp for t in aways])
    oh = 0 if off is None else off[:, 0]
    oa = 0 if off is None else off[:, 1]
    lam = np.exp(a_h + d_a + fit.home + oh)
    mu = np.exp(a_a + d_h + oa)
    prior_only = np.array([(h not in ix) or (a not in ix) for h, a in zip(homes, aways)])
    return lam, mu, prior_only


def pair_rho(lam, mu, rho, safety=0.98, cap=0.35):
    lo = np.maximum.reduce([-safety / lam, -safety / mu, np.full_like(lam, -cap)])
    hi = np.minimum.reduce([safety / (lam * mu), np.full_like(lam, safety), np.full_like(lam, cap)])
    return np.clip(rho, lo, hi)


# ---------------------------------------------------------------- walk-forward

def weekly_folds(data: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp | None = None, step_days=7):
    """Yield (fold_start, test_index) exactly as run_stage9_mle_backtest (fold windows of step_days)."""
    d = data[data.Date >= start]
    if end is not None:
        d = d[d.Date <= end]
    t = pd.Timestamp(start)
    last = d.Date.max()
    while t <= last:
        nxt = t + pd.Timedelta(days=step_days)
        idx = d.index[(d.Date >= t) & (d.Date < nxt)]
        if len(idx):
            yield t, idx
        t = nxt


def walk_forward(data: pd.DataFrame, start, end=None, *, xi=0.0018, reg=1.0, step_days=7,
                 fit_kwargs=None, predict_hook=None, train_hook=None, warm=True):
    """Generic walk-forward. Returns DataFrame of predictions (pH,pD,pA,lam,mu,...)."""
    fit_kwargs = fit_kwargs or {}
    rows = []
    prev = None
    for t, idx in weekly_folds(data, pd.Timestamp(start), end, step_days):
        train = data[data.Date < t]
        kw = dict(fit_kwargs)
        if train_hook is not None:
            kw.update(train_hook(train, t))
        x0 = None
        if warm and prev is not None and prev.teams == sorted(set(train.HomeTeam) | set(train.AwayTeam)):
            x0 = prev.extra["x"]
        fit = fit_dc(train, xi=xi, reg=reg, x0=x0, **kw)
        prev = fit
        test = data.loc[idx]
        if predict_hook is not None:
            probs, lam, mu, extra = predict_hook(fit, train, test, t)
        else:
            lam, mu, po = rates(fit, test.HomeTeam.tolist(), test.AwayTeam.tolist())
            r = pair_rho(lam, mu, fit.rho)
            P = score_probs(lam, mu, r)
            probs = outcome_probs(P)
            extra = {"prior_only": po, "P": P}
        for k, i in enumerate(idx):
            row = {"index": i, "fold_start": t, "Date": data.at[i, "Date"], "HomeTeam": data.at[i, "HomeTeam"],
                   "AwayTeam": data.at[i, "AwayTeam"], "FTHG": data.at[i, "FTHG"], "FTAG": data.at[i, "FTAG"],
                   "pH": probs[k, 0], "pD": probs[k, 1], "pA": probs[k, 2],
                   "lam": lam[k], "mu": mu[k], "n_train": len(train), "rho": fit.rho, "home_adv": fit.home}
            if "prior_only" in extra:
                row["prior_only"] = bool(extra["prior_only"][k])
            if "P" in extra:
                Pk = extra["P"][k]
                row["p_exact"] = float(Pk[min(data.at[i, "FTHG"], MAXG), min(data.at[i, "FTAG"], MAXG)])
                row["top_score"] = "%d-%d" % divmod(int(np.argmax(Pk)), MAXG + 1)
            rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- metrics

def outcome_index(hg, ag):
    hg = np.asarray(hg); ag = np.asarray(ag)
    return np.where(hg > ag, 0, np.where(hg == ag, 1, 2))


def per_match_losses(probs, y):
    probs = np.clip(np.asarray(probs, float), 1e-15, 1)
    oh = np.eye(3)[y]
    ll = -np.log(probs[np.arange(len(y)), y])
    br = ((probs - oh) ** 2).sum(1)
    cp = np.cumsum(probs, 1)[:, :2]; co = np.cumsum(oh, 1)[:, :2]
    rps = ((cp - co) ** 2).sum(1) / 2
    return ll, br, rps


def ece(probs, y, bins=10):
    """Top-label ECE plus classwise ECE (equal-width bins)."""
    probs = np.asarray(probs); oh = np.eye(3)[y]
    out = {}
    conf = probs.max(1); pred = probs.argmax(1); acc = (pred == y).astype(float)
    b = np.minimum((conf * bins).astype(int), bins - 1)
    out["top_label"] = float(sum(abs(acc[b == k].mean() - conf[b == k].mean()) * (b == k).mean()
                                 for k in range(bins) if (b == k).any()))
    cw = []
    for c in range(3):
        p = probs[:, c]; o = oh[:, c]; bb = np.minimum((p * bins).astype(int), bins - 1)
        cw.append(sum(abs(o[bb == k].mean() - p[bb == k].mean()) * (bb == k).mean()
                      for k in range(bins) if (bb == k).any()))
    out["classwise"] = float(np.mean(cw))
    return out


def summary(probs, y, dates=None):
    ll, br, rps = per_match_losses(probs, y)
    probs = np.asarray(probs)
    pred = probs.argmax(1)
    e = ece(probs, y)
    return {"n": int(len(y)), "log_loss": float(ll.mean()), "brier": float(br.mean()), "rps": float(rps.mean()),
            "accuracy": float((pred == y).mean()), "ece_top": e["top_label"], "ece_classwise": e["classwise"],
            "mean_pD": float(probs[:, 1].mean()), "obs_draw_rate": float((y == 1).mean()),
            "draw_predicted_n": int((pred == 1).sum()),
            "home_recall": float((pred[y == 0] == 0).mean()) if (y == 0).any() else None,
            "draw_recall": float((pred[y == 1] == 1).mean()) if (y == 1).any() else None,
            "away_recall": float((pred[y == 2] == 2).mean()) if (y == 2).any() else None}


def week_blocks(dates):
    iso = pd.to_datetime(pd.Series(dates)).dt.isocalendar()
    keys = list(zip(iso.year.astype(int), iso.week.astype(int)))
    groups = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    return [np.asarray(g) for g in groups.values()]


def paired_ci(diff, dates=None, samples=2000, seed=20261206, block=True):
    diff = np.asarray(diff, float)
    rng = np.random.default_rng(seed)
    if block and dates is not None:
        blocks = week_blocks(dates)
        nb = len(blocks)
        sizes = np.array([len(b) for b in blocks]); sums = np.array([diff[b].sum() for b in blocks])
        boot = np.empty(samples)
        for s in range(samples):
            c = rng.integers(0, nb, nb)
            boot[s] = sums[c].sum() / sizes[c].sum()
    else:
        boot = np.array([diff[rng.integers(0, len(diff), len(diff))].mean() for _ in range(samples)])
    return {"mean": float(diff.mean()), "lo": float(np.quantile(boot, .025)), "hi": float(np.quantile(boot, .975)),
            "p_le_0": float((boot <= 0).mean()), "method": "iso_week_block" if block else "iid", "samples": samples}


# ---------------------------------------------------------------- de-vig

def devig(odds: np.ndarray, method="shin"):
    """odds (k,3) decimal -> fair probs (k,3). Methods: proportional, shin, power, odds_ratio."""
    from scipy.optimize import brentq
    q = 1.0 / np.asarray(odds, float)
    out = np.full_like(q, np.nan)
    for i, qi in enumerate(q):
        if not np.all(np.isfinite(qi)):
            continue
        S = qi.sum()
        if method == "proportional":
            p = qi / S
        elif method == "shin":
            fn = lambda z: np.sum((np.sqrt(z ** 2 + 4 * (1 - z) * qi ** 2 / S) - z) / (2 * (1 - z))) - 1
            try:
                z = brentq(fn, 1e-9, 0.5)
                p = (np.sqrt(z ** 2 + 4 * (1 - z) * qi ** 2 / S) - z) / (2 * (1 - z))
            except ValueError:
                p = qi / S
        elif method == "power":
            fn = lambda k: np.sum(qi ** k) - 1
            try:
                k = brentq(fn, 1.0, 5.0); p = qi ** k
            except ValueError:
                p = qi / S
        elif method == "odds_ratio":
            fn = lambda c: np.sum(qi / (c + qi - c * qi)) - 1
            try:
                c = brentq(fn, 1.0, 10.0); p = qi / (c + qi - c * qi)
            except ValueError:
                p = qi / S
        else:
            raise ValueError(method)
        out[i] = p / p.sum()
    return out


def save_json(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    def conv(o):
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, (np.bool_,)): return bool(o)
        if isinstance(o, (pd.Timestamp,)): return str(o.date())
        if isinstance(o, np.ndarray): return o.tolist()
        raise TypeError(type(o))
    Path(path).write_text(json.dumps(obj, indent=1, default=conv))
