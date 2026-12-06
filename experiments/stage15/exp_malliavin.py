"""E15-21: Malliavin (Girsanov / likelihood-ratio) sensitivity prototype vs finite differences.

Model (research only, NOT connected to ALEA): within a match of length T=1
(90 min), each side's scoring intensity is a Cox process
    lambda_k(t) = L_k * exp(X_k(t)),  dX_k = kappa*(m_k - X_k) dt + sigma dW_k,  X_k(0) = m_k = 0,
and goals N_k(T) ~ Poisson(int_0^T lambda_k dt) given the path.
Target: d/dm_H  P(N_H(T) > N_A(T))   (sensitivity of home-win probability to the
home side's latent log-intensity level — a 'what if the home attack is stronger' Greek).

Estimators of the derivative:
  FD-CRN  : central finite difference, common random numbers (same Brownian path and
            same Poisson uniforms), bump h.
  MALL    : Girsanov / Malliavin weight. Bumping the drift parameter m_H by e changes the
            drift by kappa*e; the Radon–Nikodym derivative gives exactly
               d/dm_H E[F] = E[ F * int_0^T (kappa/sigma) dW_H(t) ]
            for ANY path functional F, including the discontinuous indicator. The initial
            condition X_H(0)=m_H also moves; that part enters through the
            Bismut-type weight  E[F * int_0^T a(t) Y(t)/sigma dW ] with Y=exp(-kappa t),
            a(t)=1/int Y... — to keep the estimator exact and simple we hold X_H(0)=0 fixed
            and perturb only the long-run level m_H (stated explicitly).
  REF     : conditional Monte Carlo (Skellam given the integrated intensities, exact in the
            counts) differentiated by FD with CRN on the Brownian path only — a smooth
            low-variance reference.
Reported: estimate, standard error and per-sample variance for each, and agreement.
"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path(__file__).parents[2]))
import numpy as np
from scipy.stats import skellam

L_H, L_A, KAPPA, SIGMA, T, STEPS = 1.45, 1.15, 2.0, 0.6, 1.0, 90
dt = T / STEPS


def paths(m, dW):
    X = np.zeros(dW.shape[0]); integ = np.zeros(dW.shape[0])
    for s in range(STEPS):
        integ += np.exp(X) * dt * 0.5
        X = X + KAPPA * (m - X) * dt + SIGMA * dW[:, s]
        integ += np.exp(X) * dt * 0.5
    return integ


def poisson_from_uniform(mean, u):
    # inverse-CDF Poisson so that the same u gives monotone counts (common random numbers)
    from scipy.stats import poisson
    return poisson.ppf(u, mean).astype(int)


def run(n=200_000, h=0.05, seed=20261206):
    rng = np.random.default_rng(seed)
    dWH = rng.normal(0, np.sqrt(dt), (n, STEPS)); dWA = rng.normal(0, np.sqrt(dt), (n, STEPS))
    uH, uA = rng.uniform(size=n), rng.uniform(size=n)
    IA = L_A * paths(0.0, dWA)
    IH0 = L_H * paths(0.0, dWH); IHp = L_H * paths(h, dWH); IHm = L_H * paths(-h, dWH)
    NA = poisson_from_uniform(IA, uA)
    F0 = (poisson_from_uniform(IH0, uH) > NA).astype(float)
    Fp = (poisson_from_uniform(IHp, uH) > NA).astype(float)
    Fm = (poisson_from_uniform(IHm, uH) > NA).astype(float)
    fd = (Fp - Fm) / (2 * h)
    weight = (KAPPA / SIGMA) * dWH.sum(1)                 # int_0^T kappa/sigma dW_H
    mall = F0 * weight
    # conditional MC: P(home win | intensities) = P(Skellam(IH, IA) >= 1)
    g = lambda IH: skellam.sf(0, IH, IA)
    ref = (g(IHp) - g(IHm)) / (2 * h)
    est = lambda x: {"estimate": float(x.mean()), "se": float(x.std(ddof=1) / np.sqrt(len(x))), "per_sample_var": float(x.var(ddof=1))}
    res = {"n_paths": n, "h": h, "params": dict(L_H=L_H, L_A=L_A, kappa=KAPPA, sigma=SIGMA, T=T, steps=STEPS),
           "p_home_win": float(F0.mean()), "p_home_win_conditional": float(g(IH0).mean()),
           "FD_CRN": est(fd), "MALLIAVIN_weight": est(mall), "REF_conditionalMC_FD": est(ref),
           "MALLIAVIN_weight_control_variate": est((F0 - F0.mean()) * weight)}
    res["variance_ratio_FD_over_Malliavin"] = res["FD_CRN"]["per_sample_var"] / res["MALLIAVIN_weight_control_variate"]["per_sample_var"]
    # bias of FD as h shrinks (variance blows up like 1/h for discontinuous F)
    res["FD_variance_by_h"] = {}
    for hh in (0.2, 0.05, 0.01):
        Fp = (poisson_from_uniform(L_H * paths(hh, dWH[:50000]), uH[:50000]) > NA[:50000]).astype(float)
        Fm = (poisson_from_uniform(L_H * paths(-hh, dWH[:50000]), uH[:50000]) > NA[:50000]).astype(float)
        d = (Fp - Fm) / (2 * hh)
        res["FD_variance_by_h"][str(hh)] = est(d)
    return res


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, indent=1))
    out = Path(__file__).parents[2] / "results/stage15/malliavin.json"
    out.write_text(json.dumps(r, indent=1))
