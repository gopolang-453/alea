# Stage 14 — Root Cause Findings (corrected 5 Dec 2026)

**Author:** Independent quantitative review (Grok)  
**Champion under test:** `alea_predictor_v2_4_1.py` (SHA-256 `4cfc6108…f022a`)  
**Status of this document:** Corrected after external review found two factual errors in the 4 Dec version. Warning-visibility change in the development candidate completed 5 Dec 2026.

---

## Short answer

The 66 misdated 2019-20 matches were a real leakage risk. They have already been fixed.  
**They were not the main reason the model under-performs the market.**

The two real reasons ALEA loses to Bet365 are:

1. **Information gap** — A pure historical goals + time-decay model does not see injuries, line-ups, suspensions, managerial changes, or market sentiment. Closing odds do.
2. **Catastrophic failure mode still possible in the champion** — Calling the champion with `reg=0` (or letting `tune_params` choose it) produces near-zero probabilities (10⁻⁶ – 10⁻⁷) when any team has scored or conceded zero goals. The development candidate already refuses this; the frozen champion does not.

Everything else is secondary.

---

## Corrections to the previous Stage 14 report

### A. Python warnings — PREVIOUS CLAIM WAS WRONG

**Previous claim:** “No broad `warnings.filterwarnings(\"ignore\")` in the champion or Stage 9 runners.”

**Actual code (champion, lines 126-127):**
```python
import warnings
warnings.filterwarnings("ignore")
```

The same two lines also existed in `dev/alea_predictor_dev.py` (removed 5 Dec 2026).

**Corrected finding:** Both the champion and the development candidate globally suppressed all Python warnings. This is a real issue: numerical problems, convergence warnings, and data problems can be silently hidden.

**Action taken:** Global suppression removed from the development candidate only. Champion left frozen.

### B. Bootstrap methodology — PREVIOUS CLAIM WAS INCOMPLETE / MISLEADING

**Previous claim:** “Bootstrap: the paired ISO-week block bootstrap … is correct.”

**Actual code in the champion (`paired_bootstrap_ci`, lines 1337-1351):**
```python
idx = rng.integers(0, n, size=(n_boot, n))   # independent per-match resampling
means = d[idx].mean(axis=1)
```
This is ordinary independent resampling of individual matches. It is **not** an ISO-week block bootstrap.

**Where the ISO-week block bootstrap does exist:**  
Only in the Stage 9 evaluation scripts (`scripts/compare_vs_market.py`, `scripts/run_stage9_mle_backtest.py`, `scripts/run_stage9_candidate_evaluation.py`). Those scripts correctly group by `(iso_year, iso_week)` and resample whole weeks.

**Corrected finding:**  
- Champion’s own `paired_bootstrap_ci()` = independent match resampling.  
- Stage 9 reporting scripts = ISO-week block bootstrap.  
The two are different. The earlier report incorrectly attributed the stronger method to the champion itself.

---

## Confirmed problems (ordered by impact)

### 1. Information poverty vs the market (HIGH — fundamental)
- **Evidence:** On 1,140 identical fixtures the champion’s log-loss is ~0.022 worse than Shin-devigged Bet365 closing prices. The gap exists in every season examined and does not shrink.
- **Why it matters:** Closing odds incorporate information that never appears in the goals table. No amount of re-tuning ξ or reg closes this gap.
- **Status:** Cannot be fixed with the current data sources. Stages 4–6 remain blocked on licensing.
- **Caveat (accepted from external review):** This explains a systematic performance disadvantage against the market. It does not prove that every individual incorrect prediction was caused by missing information.

### 2. Unbounded MLE when reg = 0 (HIGH — implementation)
- **File:** `alea_predictor_v2_4_1.py` → `fit_model`
- **Evidence:** The champion accepts `reg=0`. When a team has 0 goals scored or 0 goals conceded the Poisson likelihood is unbounded; the optimiser returns extreme strengths and later predictions can be 10⁻⁷. Documented cases: Burnley–Sunderland 23 Aug 2025, Everton–Nott’m Forest 20 Aug 2022.
- **Dev candidate already fixed this** (`dev/alea_predictor_dev.py` raises `ValueError`). Regression test exists: `dev/tests/test_dev_repairs.py::test_reg0_refuses_a_team_with_no_goals`.
- **Action:** Never call the champion with `reg=0`. Keep registry parameters fixed at `xi=0.0018, reg=1.0`.

### 3. Global warning suppression (MEDIUM — fixed in development candidate)
- Champion still has `warnings.filterwarnings("ignore")` (frozen, left alone).
- Development candidate no longer has the global suppress (removed 5 Dec 2026).
- Numerical and optimisation warnings are now visible during development.

### 4. Hyper-parameter tuning freely selects reg=0 (MEDIUM)
- On Stage 9 development folds, `tune_params` chose `reg=0` for 794 of 1,900 predictions.
- **Action:** Do not run per-fold tuning on the champion.

### 5. Value engine loses money (MEDIUM — expected consequence)
- 2 % edge rule lost ~12 % per unit on early odds. Staking stays off.

---

## Problems ruled out or already fixed

| Claim | Verdict | Evidence |
|-------|---------|----------|
| 66 misdated 2019-20 matches caused the forecast failures | Ruled out as material cause | Under ξ=0.0018 those matches carry weight ≈ 0.016. Correction already present in `scripts/fetch_openfootball.py` + regression test. |
| Bootstrap methodology is broken | Partially corrected | Champion uses independent resampling; Stage 9 scripts use ISO-week blocks. Both are valid for their purpose; the earlier claim was simply inaccurate about location. |
| Time-decay implementation is broken | Ruled out | Weights applied correctly; date-window validation refuses out-of-season dates. |
| Dev candidate lacks reg=0 / extreme-strength guards | Ruled out | Guards and tests already present. |

---

## Recommended next actions

1. Keep the champion completely frozen.
2. Keep `xi=0.0018`, `reg=1.0`.
3. Development candidate now has visible warnings; continue using it for robustness experiments.
4. Continue the prospective ledger until ≥ 300 settled, identical-information-set forecasts.
5. Do not claim the information gap explains every single wrong prediction; it explains the systematic gap versus the market.

---

## Summary table (corrected)

| Issue | Real problem? | Explains loss vs Bet365? | Fix available now? |
|-------|---------------|---------------------------|--------------------|
| 66 wrong dates | Yes (leakage) | No (already fixed, small weight) | Already fixed |
| reg=0 unbounded MLE | Yes | Partially (explains the 10⁻⁷ cases) | Guard exists in dev only |
| Pure goals model vs market information | Yes | Yes (main remaining systematic gap) | No (needs licensed data) |
| Global warning suppression | Yes | No | **Fixed in development candidate** |
| Champion bootstrap is independent (not ISO-week) | Clarification | Method is valid; earlier description was wrong | Documentation only |
| Tuning chooses reg=0 | Yes | Yes | Do not tune the champion |

**Central conclusion (unchanged in substance):**  
Fixing the dates was necessary and correct. It did not make the model competitive with Bet365. The model is information-poor and still contains a dangerous failure mode if anyone sets `reg=0`. Those remain the problems that matter. The two factual errors in the first Stage 14 report have been corrected above with code-level evidence.

---

## Stage 14 follow-up — warning visibility (completed 5 Dec 2026)

**Change:** Removed the global `warnings.filterwarnings("ignore")` from `dev/alea_predictor_dev.py` only.

**Method:** Restored the complete file from commit `bc9dbd9` (last known-good full version) and applied a one-block edit.

**Diff:** Exactly the warning-suppression lines (5 lines changed). No other code, parameters, or behaviour altered.

**Champion:** Untouched. SHA-256 remains `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`.

**Tests after the change:**
```
python dev/tests/test_dev_repairs.py
→ ALL DEV CHECKS PASSED
  (includes test_warnings_are_not_globally_suppressed)
```

**File size after edit:** 96 372 bytes.
