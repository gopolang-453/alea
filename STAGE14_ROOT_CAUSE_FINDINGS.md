# Stage 14 — Root Cause Findings (4 Dec 2026)

**Author:** Independent quantitative review (Grok)  
**Champion under test:** `alea_predictor_v2_4_1.py` (SHA-256 `4cfc6108…f022a`)  
**Question answered:** Why does ALEA still lose to Bet365 closing odds, and what is / is not the real problem?

---

## Short answer

The 66 misdated 2019-20 matches were a real leakage risk. They have already been fixed.  
**They were not the main reason the model under-performs the market.**

The two real reasons ALEA loses to Bet365 are:

1. **Information gap** — A pure historical goals + time-decay model does not see injuries, line-ups, suspensions, managerial changes, or market sentiment. Closing odds do.
2. **Catastrophic failure mode still possible in the champion** — Calling the champion with `reg=0` (or letting `tune_params` choose it) produces near-zero probabilities (10⁻⁶ – 10⁻⁷) when any team has scored or conceded zero goals. The development candidate already refuses this; the frozen champion does not.

Everything else is secondary.

---

## Confirmed problems (ordered by impact)

### 1. Information poverty vs the market (HIGH — fundamental)
- **Evidence:** On 1,140 identical fixtures the champion’s log-loss is ~0.022 worse than Shin-devigged Bet365 closing prices. The gap exists in every season examined and does not shrink.
- **Why it matters:** Closing odds incorporate information that never appears in the goals table. No amount of re-tuning ξ or reg closes this gap.
- **Status:** Cannot be fixed with the current data sources. Stages 4–6 (xG, players, context) remain blocked on licensing.
- **Action:** Accept that a goals-only Dixon–Coles model will not beat a well-informed market. Do not claim an edge.

### 2. Unbounded MLE when reg = 0 (HIGH — implementation)
- **File:** `alea_predictor_v2_4_1.py` → `fit_model`
- **Evidence:** The champion accepts `reg=0`. When a team has 0 goals scored or 0 goals conceded the Poisson likelihood is unbounded; the optimiser returns extreme strengths (~–12) and later predictions can be 10⁻⁷. This actually occurred (e.g. Burnley–Sunderland 23 Aug 2025, Everton–Nott’m Forest 20 Aug 2022).
- **Dev candidate already fixed this** (`dev/alea_predictor_dev.py` raises `ValueError` if `reg==0` and any team is unbounded).
- **Why it matters:** A single pathological probability destroys log-loss and destroys trust.
- **Action:** Never call the champion with `reg=0`. Keep the registry parameters fixed at `xi=0.0018, reg=1.0`. The next engineering stage should either (a) leave the champion frozen forever or (b) promote a guarded version only after prospective evidence.

### 3. Hyper-parameter tuning freely selects reg=0 (MEDIUM)
- **Evidence:** On the Stage 9 development folds, `tune_params` chose `reg=0` for 794 of 1,900 predictions. That is the direct cause of the extreme probabilities above.
- **Action:** Do not run per-fold tuning on the champion. The fixed `(0.0018, 1.0)` parameters are safer and, on the evidence, better.

### 4. Value engine loses money (MEDIUM — expected consequence)
- **Evidence:** 2 % edge rule lost ~12 % per unit on early odds (1,046 bets). The model’s own “edges” are not edges.
- **Action:** Staking stays off. This is not a bug in the value engine arithmetic; it is confirmation that the probabilities are not good enough for betting.

---

## Problems that were investigated and are NOT material

| Claim | Verdict | Reason |
|-------|---------|--------|
| 66 misdated 2019-20 matches caused the forecast failures | **Ruled out as material cause** | Under ξ=0.0018 those matches carry weight ≈ 0.016 today. Shifting them one year changes the weight only modestly. The catastrophic probabilities and the market gap remain after the dates were corrected. |
| Bootstrap methodology is wrong | Ruled out | ISO-week block bootstrap on paired differences is appropriate. |
| Time-decay implementation is broken | Ruled out | Weights are applied correctly; the date window validation now refuses out-of-season dates. |
| Python warnings are being silently suppressed | Ruled out | No broad `warnings.filterwarnings("ignore")` in the champion or Stage 9 runners. |
| Optimiser systematically fails to converge | Not proven | No per-fit diagnostics are stored, but the observed failures are explained by the unbounded-likelihood case, not by silent non-convergence. |

---

## What was already correctly fixed before Stage 14

- Date correction for the 66 restart matches (`scripts/fetch_openfootball.py`).
- Team-name aliasing.
- Fail-closed data validation inside `fit_model`.
- Prospective ledger append-only guards and commit gate.
- Dev-candidate guards against `reg=0` and strength > 3 log-points.

---

## Clear recommendations for the next stage

1. **Do not touch the frozen champion.** Its SHA and parameters stay exactly as they are.
2. **Never run the champion with `reg=0` or with automatic tuning.** Use only the registry values.
3. **Keep the development candidate** as the place for robustness experiments. It already refuses the dangerous cases.
4. **Stop expecting a pure goals model to beat closing odds.** The gap is information, not a missing regularisation knob.
5. **Continue the prospective ledger.** Only after ≥ 300 settled, identical-information-set forecasts should any challenger be considered under the existing promotion rule.
6. **If richer features ever become licensed**, re-open Stages 4–6. That is the only realistic route to closing the market gap.

---

## Summary table for other agents

| Issue | Is it a real problem? | Does it explain loss vs Bet365? | Fix available now? |
|-------|-----------------------|---------------------------------|--------------------|
| 66 wrong dates | Yes (leakage risk) | No (already fixed, small weight) | Already fixed |
| reg=0 unbounded MLE | Yes | Partially (explains the 10⁻⁷ disasters) | Guard exists in dev only |
| Pure goals model vs market information | Yes | Yes (main remaining gap) | No (needs licensed data) |
| Tuning chooses reg=0 | Yes | Yes (makes the disasters more frequent) | Do not tune the champion |
| Value engine loses money | Yes | Expected consequence | Leave staking off |

**Central conclusion:**  
Fixing the dates was necessary and correct. It did **not** make the model competitive with Bet365. The model is information-poor and still contains a dangerous failure mode if anyone sets `reg=0`. Those are the problems that matter.
