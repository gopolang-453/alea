# Research: Draw Probability Modelling Through Mathematical Relationships

**Branch:** `research/draw-mathematical-alternatives`  
**Created:** 2026-12-13  
**Status:** Experimental research only. Champion frozen.

## Non-negotiable constraints

- Champion file `alea_predictor_v2_4_1.py` (SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`) is **never modified**.
- No experimental outputs are written to the prospective production ledger.
- No use of the 30-match prospective sample for design, tuning or selection.
- All experiments use chronological walk-forward validation only.

## Purpose

Investigate whether alternative mathematical representations of team strengths, expected goals and scoring dependence can produce better-calibrated draw probabilities (and better overall 1X2 probabilities) than the current Dixon–Coles implementation.

This is **not** an attempt to artificially raise the number of draws selected as most-likely outcomes.

## Contents of this folder

| Path | Description |
|------|-------------|
| `RESEARCH_REPORT.md` | Full research report: literature, hypotheses, candidates, evaluation protocol, recommendations |
| `candidates/` | Implemented isolated Candidate A and Candidate B model implementations |
| `experiments/` | Walk-forward evaluation scripts and result registers |
| `docs/` | Mathematical derivations and notes |

## Current evidence (from Stages 15–17)

- Dixon–Coles mathematics are correct.
- Historical draw level (2 280 matches) is well calibrated (mean p(D) 0.234 vs observed 0.236).
- In the 30 settled prospective fixtures the champion never selected a draw as most likely while 12 draws occurred. Expected draws under the model’s own probabilities: 7.7. Exact Poisson-binomial p ≈ 0.12 (not an alarm).
- Four simple draw corrections were already rejected on validation seasons.

Zero top-1 draw predictions is **structurally expected** for a calibrated model whose p(D) values rarely exceed ~0.32. It is not, by itself, proof of a mathematical flaw. The research programme tests whether a different model can improve proper scores and calibration.

## Next steps

1. Implement Candidate A (bivariate Poisson) and Candidate B (diagonal-inflated bivariate Poisson).
2. Run chronological walk-forward against the champion.
3. Record all metrics in the experiment register.
4. Only candidates whose log-loss CI lies entirely below the champion become eligible for further scrutiny.

See `RESEARCH_REPORT.md` for full detail.
