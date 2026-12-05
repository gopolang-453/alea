# Stage 14 — Root Cause Findings (corrected 5 Dec 2026)

**Author:** Independent quantitative review (Grok)  
**Champion under test:** `alea_predictor_v2_4_1.py` (SHA-256 `4cfc6108…f022a`)  
**Status of this document:** Corrected after external review found two factual errors in the 4 Dec version. Controlled date and fixture experiments completed 5 Dec 2026.

---

## Short answer

The 66 misdated 2019-20 matches were a real leakage risk. They have already been fixed.  
**They were not the main reason the model under-performs the market, nor the cause of the eight listed forecast outcomes.**

Evidence from a controlled reconstruction (identical model, identical parameters, only dates changed) shows probability shifts of < 0.1 percentage points. The eight actual results all carried model probability ≥ 0.22 under the recorded champion forecasts.

---

## Stage 14 controlled experiments (5 Dec 2026)

### 1. Source restoration status

**Outstanding.** The development candidate on GitHub does not yet match the verified local file (96 372 bytes, SHA-256 `9272923a4379cbb96e590dc6024c84177f449a7e185a844a890ad0691d8449f3`). Local verification and tests are complete; the final push is pending a method that can transmit the full file. Champion remains untouched at SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`.

### 2. 66-date experiment — RECONSTRUCTION (not exact historical replay)

**Why reconstruction:** The original 2 770-row training snapshot used for the prospective forecasts is not present in the repository. This experiment rebuilds training data from OpenFootball 2019-20…2024-25 and therefore cannot claim to reproduce the exact information set of any prior published forecast.

**Method**
- Champion parameters fixed: ξ = 0.0018, reg = 1.0.
- Two training sets identical except for the 66 2019-20 dates (original 2019-07-xx vs corrected 2020-07-xx).
- Fit both, predict the same eight fixtures under identical conditions.
- Change only the dates; no other corrections or model changes.

**Results (eight fixtures)**

| Fixture | Orig H/D/A | Corr H/D/A | ΔH (pp) | ΔD (pp) | ΔA (pp) | Actual | p(act) orig | p(act) corr |
|---------|------------|------------|---------|---------|---------|--------|-------------|-------------|
| Arsenal–Man City | 0.399/0.258/0.343 | 0.399/0.258/0.344 | −0.09 | +0.01 | +0.08 | 2–2 | 0.258 | 0.258 |
| Brighton–Newcastle | 0.278/0.227/0.495 | 0.279/0.227/0.495 | +0.05 | +0.01 | −0.06 | 0–1 | 0.495 | 0.495 |
| Everton–Liverpool | 0.192/0.239/0.570 | 0.191/0.239/0.570 | −0.02 | −0.01 | +0.02 | 1–1 | 0.239 | 0.239 |
| Fulham–Bournemouth | 0.460/0.244/0.296 | 0.460/0.244/0.296 | +0.02 | 0.00 | −0.03 | 1–2 | 0.296 | 0.296 |
| Ipswich–Aston Villa | 0.166/0.201/0.633 | 0.166/0.201/0.632 | +0.01 | +0.02 | −0.03 | 2–2 | 0.201 | 0.201 |
| Man Utd–Brentford | 0.387/0.251/0.362 | 0.388/0.251/0.361 | +0.07 | 0.00 | −0.07 | 0–4 | 0.362 | 0.361 |
| Nott’m Forest–Chelsea | 0.318/0.252/0.430 | 0.318/0.252/0.430 | +0.05 | 0.00 | −0.05 | 3–2 | 0.318 | 0.318 |
| Sunderland–Tottenham | 0.424/0.241/0.335 | 0.424/0.241/0.335 | +0.01 | 0.00 | −0.01 | 0–2 | 0.335 | 0.335 |

- Mean absolute probability change (avg H/D/A): **0.030 pp**
- Maximum |Δ| on any single outcome: **0.093 pp**
- Mean log-loss on the eight actual outcomes: orig 1.1960, corr 1.1962 (Δ +0.0002)

**Finding:** Correcting the 66 dates produces negligible change in the probabilities of these fixtures under the champion parameters. The date corruption is not a material cause of the observed forecast outcomes.

**Limitation:** Reconstruction uses data only through 2024-25 and a different cutoff from the live prospective run (which had 2 770 matches including 2025-26 results). The absolute probability levels therefore differ from the ledger values; the *differences* caused by the date correction are the object of the experiment and are robustly small.

### 3. Eight-fixture investigation (recorded ledger probabilities)

Probabilities below are the ones actually published by the champion on 2026-11-24.

| Fixture | Recorded pH/pD/pA | Actual | p(actual) | Most-likely | Classification |
|---------|-------------------|--------|-----------|-------------|----------------|
| Arsenal–Man City | 0.460/0.277/0.263 | 2–2 (D) | 0.277 | H | Reasonable alternative (p≥0.25) |
| Brighton–Newcastle | 0.503/0.240/0.257 | 0–1 (A) | 0.257 | H | Reasonable alternative (p≥0.25) |
| Everton–Liverpool | 0.253/0.270/0.477 | 1–1 (D) | 0.270 | A | Reasonable alternative (p≥0.25) |
| Fulham–Bournemouth | 0.374/0.280/0.346 | 1–2 (A) | 0.346 | H | Reasonable alternative (p≥0.25) |
| Ipswich–Aston Villa | 0.233/0.228/0.539 | 2–2 (D) | 0.228 | A | Plausible underdog (0.15–0.25) |
| Man Utd–Brentford | 0.399/0.251/0.350 | 0–4 (A) | 0.350 | H | Reasonable alternative (p≥0.25) |
| Nott’m Forest–Chelsea | 0.362/0.267/0.370 | 3–2 (H) | 0.362 | A | Reasonable alternative (p≥0.25) |
| Sunderland–Tottenham | 0.354/0.295/0.350 | 0–2 (A) | 0.350 | H | Reasonable alternative (p≥0.25) |

- Most-likely outcome matched actual: **0 / 8**
- Mean log-loss on the eight actual outcomes: **1.201**
- Lowest p(actual) among the eight: **0.228** (Ipswich–Villa draw)

**Finding:** None of the eight results was a catastrophic low-probability event under the model. All actual outcomes carried model probability ≥ 0.22. This is consistent with ordinary match uncertainty and the known calibration gap versus the market; it is **not** evidence of a date-corruption signature or of a single systemic data bug that selectively destroyed these forecasts.

No injury, lineup or suspension explanations are offered — none are required by the probability numbers and none are supported by evidence inside the repository.

### 4. Confirmed vs hypothesis

| Statement | Status |
|-----------|--------|
| 66 misdated 2019-20 matches existed | Confirmed |
| Correcting them changes 1X2 probabilities by more than ~0.1 pp on these fixtures | **Ruled out** by the reconstruction |
| Date corruption was the material cause of the eight forecast outcomes | **Ruled out** |
| The eight actual results were assigned near-zero probability by the model | **Ruled out** (all ≥ 0.22) |
| The model’s most-likely outcome was wrong on all eight | Confirmed (0/8) |
| This pattern is explained by ordinary uncertainty + known market gap | Supported by the probability levels |

### 5. Remaining uncertainties

- Exact numerical effect of the 66-date shift on the *original* 2 770-match training window cannot be recovered without that snapshot.
- Whether a larger chronological hold-out would show a similarly tiny effect is not tested here (the reconstruction already indicates the weights under ξ=0.0018 are small).
- Source restoration of `dev/alea_predictor_dev.py` remains outstanding on GitHub.

### 6. Recommended next experiments (evidence-driven only)

1. Complete the source restoration so the warning-visibility regression test passes on GitHub.
2. When the original 2 770-row snapshot (or an equivalent fingerprinted training frame) is recovered, re-run the paired date experiment as an exact replay rather than a reconstruction.
3. Continue the prospective ledger until n ≥ 300 settled fixtures before any promotion discussion.
4. Do not retune ξ or reg on the existing sample; the date experiment shows no material lever there for these failures.

---

## Earlier findings (still valid)

### Information gap vs Bet365 (HIGH)
On 1 140 identical fixtures the champion’s log-loss is ~0.022 worse than Shin-devigged Bet365 closing prices. The gap exists in every season and does not shrink. Closing odds incorporate information that never appears in the goals table.

### Unbounded MLE when reg = 0 (HIGH)
The champion still accepts `reg=0`. When a team has scored or conceded zero goals the likelihood is unbounded and probabilities can reach 10⁻⁷. The development candidate refuses this case.

### Global warning suppression
Present in the champion (frozen). Removed from the development candidate (local verification complete; GitHub push outstanding).

**Central conclusion:**  
Fixing the dates was necessary hygiene. It did not make the model competitive with Bet365 and it does not explain the eight listed outcomes. The model is information-poor relative to the market and still contains a dangerous failure mode if anyone sets `reg=0`. Those remain the problems that matter.
