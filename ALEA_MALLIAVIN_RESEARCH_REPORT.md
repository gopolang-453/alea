# ALEA Malliavin calculus research investigation (Stage 15, E15-21)

Status: **research prototype only — not connected to ALEA, not a predictive improvement.**
Code: `experiments/stage15/exp_malliavin.py`. Output: `results/stage15/malliavin.json`.

## 1. Question

Can Malliavin calculus (stochastic-calculus integration by parts) give ALEA better probability sensitivities? These sensitivities would be "Greeks", such as how much \(P(\text{home win})\) changes when a team's latent scoring strength changes. The test was whether it does better than ordinary numerical differentiation, and whether there is a setting in which it is the right tool.

## 2. Where it can and cannot apply

The champion is a **static** Dixon–Coles model. Given (λ, μ, ρ), every market probability is a finite sum of Poisson terms (`exact_markets`) and is a smooth, closed-form function of the parameters. Its derivatives are available analytically, or by automatic or finite differentiation with negligible error. **In the current ALEA there is nothing for Malliavin calculus to improve.** Introducing it would add complexity without any change to the forecasts.

Malliavin weights become useful only when **three** conditions hold together:

1. the model is driven by a diffusion, such as a continuous-time latent intensity;
2. the payoff is path-dependent and discontinuous, for example an indicator such as "home leads at full time";
3. no conditional closed form is available.

That describes a possible future in-play model, not the pre-match model.

## 3. Prototype model

For each side \(k \in \{H, A\}\) over one match (\(T=1\)):

\[ \lambda_k(t) = L_k e^{X_k(t)},\qquad dX_k = \kappa (m_k - X_k)\,dt + \sigma\, dW_k,\quad X_k(0)=0, \]

and goals \(N_k(T)\) follow a Poisson distribution with mean \(\int_0^T \lambda_k\,dt\) given the path (a Cox process). The parameters are \(L_H=1.45\), \(L_A=1.15\), \(\kappa=2\), \(\sigma=0.6\), using a 90-step Euler scheme.

The target is \(\partial_{m_H} P(N_H(T) > N_A(T))\): the sensitivity of the home-win probability to the home side's long-run log-intensity level.

**Malliavin/Girsanov weight.** Perturbing \(m_H\) by \(\varepsilon\) changes the drift by \(\kappa\varepsilon\). By Girsanov's theorem the derivative of the likelihood ratio at \(\varepsilon=0\) is \(\int_0^T (\kappa/\sigma)\,dW_H\). Hence, for any square-integrable path functional \(F\), including the discontinuous indicator:

\[ \partial_{m_H}\mathbb E[F] = \mathbb E\Big[F \int_0^T \tfrac{\kappa}{\sigma}\, dW_H(t)\Big]. \]

This identity is also exact for the Euler-discretised scheme: the per-step Gaussian density's score is \(\kappa\,\Delta W/\sigma\). The perturbation acts on \(m_H\) only, with \(X_H(0)\) held fixed, and the estimator is stated for exactly that perturbation.

## 4. Results (200,000 paths, seed 20261206)

\(P(\text{home win}) = 0.4439\), against 0.4430 by conditional Monte Carlo.

| Estimator | Estimate | SE | Per-sample variance |
|---|---:|---:|---:|
| Finite difference, common random numbers, h=0.05 | 0.2122 | 0.0032 | 2.08 |
| Malliavin weight | 0.2156 | 0.0050 | 4.97 |
| Malliavin weight + control variate (F − E F) | 0.2158 | 0.0037 | 2.70 |
| **Reference: conditional MC (exact Skellam given intensities) + FD** | **0.2139** | **0.00006** | **0.00078** |

These are finite-difference variances by bump size on 50,000 paths, all with common random numbers:

| h | Estimate | Per-sample variance |
|---:|---:|---:|
| 0.20 | 0.2140 | 0.49 |
| 0.05 | 0.2056 | 2.01 |
| 0.01 | 0.2190 | 10.90 |

## 5. Findings

1. **Correctness.** All estimators agree with the reference to within about 1 standard error, so the Girsanov weight is verified.
2. **The expected trade-off is reproduced.** Finite-difference variance grows like \(1/h\) for a discontinuous payoff, while the Malliavin estimator's variance does not depend on \(h\) and it has no discretisation bias. With the control variate, Malliavin beats finite differences for \(h \lesssim 0.04\). It loses at larger \(h\), where the finite-difference bias is still small.
3. **Exploiting the model's structure is far better than either.** Conditioning on the intensity paths and using the exact Skellam probability reduces the variance by a factor of about 3,500. Any future ALEA in-play model should use conditional (Rao–Blackwellised) estimators first.
4. **No forecasting relevance today.** Sensitivities do not change probabilities. A continuous-time intensity model could only be fitted and validated with timestamped in-play event data (goal minutes, cards, substitutions), which ALEA does not hold under a suitable licence (`ALEA_MARKET_INFORMATION_GAP_REPORT.md`).

## 6. Decision

Kept as a documented research prototype. It is **not** connected to the champion or the pipeline. Revisit only if ALEA builds an in-play model with licensed event-time data, and then compare against conditional Monte Carlo, not just finite differences.
