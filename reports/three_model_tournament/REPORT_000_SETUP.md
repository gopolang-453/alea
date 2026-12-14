# ALEA three-model prospective tournament — REPORT 000 (setup)

**Report date:** 14 December 2026  
**Repository:** `gopolang-453/alea`  
**Task:** Compare frozen champion vs Bivariate Poisson vs Diagonal-inflated Bivariate Poisson on identical upcoming Premier League fixtures (first window 19–21 December 2026).

## 1. What was inspected

### Production champion (Model A)
- File: `alea_predictor_v2_4_1.py`
- SHA-256 (from `SHA256SUMS.txt` and `config/model_registry.json`):  
  `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`
- Version: `alea-dc-v2.4.1`
- Status: **frozen**, production, already generating prospective forecasts via the official workflow.
- Parameters: ξ = 0.0018, reg = 1.0
- Confirmed unchanged by this session.

### Research branch `research/draw-mathematical-alternatives`
Inspected tree, experiment register, Stage 15–17 code, and draw-specific files:

- `ALEA_EXPERIMENT_REGISTER.md`
- `experiments/stage15/` (DC variants, post-hoc layers, market comparisons)
- `experiments/stage16/` (promoted-team offset, paper trial, kickoff evidence)
- `experiments/stage17/E17_PREREGISTRATION.json`
- `experiments/stage17/e17_draw.py`
- `experiments/stage17/draw_audit.py`
- `docs/STAGE17_DRAW_MONITORING.md`
- `config/model_registry.json` (main)

**Result of inspection:**  
No implementation of a full **Bivariate Poisson** model or a **Diagonal-inflated Bivariate Poisson** model exists in the repository (neither on `main` nor on the research branch).

What *does* exist for draw work:
- Post-hoc adjustments on the champion’s already-fitted λ, μ, ρ (fixed-ρ, draw-shift, Platt scaling, draw-floor) — Stage 17 candidates A–D.
- These are recalibrations of the champion’s 1X2 probabilities; they are **not** independent bivariate Poisson generative models.
- All four Stage 17 candidates were rejected under the pre-registered acceptance rule (validation log-loss / Brier did not meet the required criteria).
- Shadow challengers already registered (Elo ordered logit, DC+Elo average, promoted-team offset) are unrelated to bivariate Poisson.

Code search for “bivariate”, “BivariatePoisson”, “diagonal_inflated”, “dibp”, “bp_poisson” returned zero hits across the repository.

### Ability to generate complete forecasts
| Capability | Model A (champion) | Model B (Bivariate Poisson) | Model C (Diagonal-inflated BP) |
|---|---|---|---|
| Full 1X2 probabilities | Yes | **Not available** | **Not available** |
| Expected goals (λ_h, λ_a) | Yes | **Not available** | **Not available** |
| Scoreline probability matrix | Yes | **Not available** | **Not available** |
| Most-likely scorelines | Yes | **Not available** | **Not available** |
| Prospective pipeline integration | Yes (live) | No | No |
| Independent parameter fitting | Yes (frozen) | No code | No code |

## 2. What was implemented

Nothing was implemented beyond documentation.

- No new model code was added.
- No experimental ledger was created (would be empty for Models B and C).
- No forecasts were generated for Models B or C.
- The production champion and its ledger were left completely untouched.
- The official weekly prospective workflow continues to operate normally.

## 3. What was tested

| Test | Result |
|---|---|
| Champion SHA-256 verification | **Passed** (matches registry and SHA256SUMS.txt) |
| Presence of Bivariate Poisson implementation | **Failed / absent** |
| Presence of Diagonal-inflated BP implementation | **Failed / absent** |
| Ability of either alternative to emit valid 1X2 + score matrix | **Blocked** |
| Production workflow unaffected | Confirmed (no files under production paths modified) |

No unit tests for non-existent models were executed (they do not exist).

## 4. Models readiness

| Model | Ready for prospective tournament? | Reason |
|---|---|---|
| **A – alea-dc-v2.4.1** | **Yes** | Frozen, verified, already producing the 19–21 Dec forecasts in the official ledger. |
| **B – Bivariate Poisson** | **No** | Implementation does not exist in the repository. |
| **C – Diagonal-inflated Bivariate Poisson** | **No** | Implementation does not exist in the repository. |

## 5. Exact blockers

1. **Missing implementation** of both requested alternative models.  
   There is no source file that defines the bivariate Poisson probability mass function, the diagonal-inflation adjustment, parameter estimation (MLE or otherwise), or a forecast interface that can accept the same pre-match inputs the champion uses.

2. **No historical fitting code** for either alternative that follows the repository’s chronological walk-forward methodology and prevents future-data leakage.

3. **No evaluation harness** that can produce the required metrics (log-loss, Brier, RPS, draw calibration, reliability) for these specific models on identical fixtures.

4. Implementing them from scratch inside this session would require:  
   - deriving and coding the full likelihoods,  
   - recovering and fingerprinting a suitable historical dataset,  
   - running multi-season walk-forward validation,  
   - writing tests for probability normalisation, score matrices, append-only ledger behaviour,  
   - and only then generating pre-kickoff forecasts.  
   That work is outside the scope of a safe, auditable one-session setup and would risk incomplete or leaking models.

## 6. Ledger and forecasting procedure (planned, not yet created)

When Models B and C become available, the intended experimental ledger will be:

```
data/three_model_tournament/
  ledger.sqlite          # append-only
  forecasts/             # per-run CSVs / JSONs
  evaluation/            # post-settlement metrics
```

Schema (planned columns):
- fixture_key, home, away, kickoff_utc, forecast_utc
- model_id, model_version, code_sha
- p_home, p_draw, p_away
- lambda_home, lambda_away
- top_scorelines (JSON), score_matrix_hash
- input_data_fingerprint, parameters_json

All predictions must be written **before** kick-off. No back-fills after the fact.

## 7. Evaluation methodology (for when models exist)

After the 19–21 December fixtures settle, evaluate on the **exact same settled set**:

- 1X2 most-probable-outcome accuracy
- Multiclass log-loss
- Multiclass Brier score
- Ranked Probability Score
- Draw calibration (reliability tables / bins, not just mean vs rate)
- Mean predicted P(draw) vs actual draw frequency
- Home / away probability calibration

Disclose any missing forecasts, postponements or voids. Sample size will be small (~10); conclusions remain provisional until the repository’s 300-paired-settled-fixture gate is approached.

## 8. Known limitations

- Only Model A currently has prospective forecasts for the target window (recorded by the official workflow on 14 Dec 2026).
- Ranking the three models is **impossible** until Models B and C can emit valid, pre-kickoff predictions on the same fixtures.
- Stage 17 post-hoc draw adjustments are **not** substitutes for the requested bivariate Poisson models; they were already rejected under pre-registration and remain research-only.
- Any future implementation of B or C must be developed on a research branch, pass historical walk-forward tests, and be registered as a shadow challenger before any prospective write.

## 9. Status and next actions required from the owner / next agent

**Current status:** Tournament cannot start. Only the champion is operational.

**Required before REPORT_001 (first forecasts) can be published:**

1. Implement (or import and adapt) a complete, tested Bivariate Poisson model that can fit on the same historical data the champion uses and emit full 1X2 + score matrices.
2. Implement (or import and adapt) a complete, tested Diagonal-inflated Bivariate Poisson model with the same interface.
3. Write unit tests covering probability normalisation, score-matrix sums, identical fixture coverage, append-only ledger behaviour, and reproducibility.
4. Run historical walk-forward evaluation against the frozen champion on identical fixtures and publish a separate research report.
5. Only then generate pre-kickoff forecasts for the next eligible window and write them to an independent experimental ledger.

Until the above is complete, any claim that “three models have predicted the 19–21 December fixtures” would be false.

## 10. Champion protection confirmation

- Champion source file: **unchanged**
- Champion SHA-256: **unchanged**
- Registry status: **unchanged**
- Production prospective ledger: **unchanged** by this work
- Official weekly workflow: **unaffected**

---
This report records the inspection outcome and blockers only. No experimental forecasts were invented. No production safeguards were weakened.
