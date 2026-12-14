# ALEA prospective draw-monitoring report — 000 (start-up)

**Report date:** 14 December 2026  
**Monitoring start:** 14 December 2026  
**Production model:** `alea-dc-v2.4.1` (frozen champion)  
**Purpose:** Measure whether ALEA's prospective forecasts continue to underestimate Premier League draws. This is a monitoring protocol and baseline report, not a claim that a new model has fixed the problem.

## 1. Why this report exists

ALEA must publish forecasts before kick-off, preserve them unchanged, and compare them with final results. This report establishes a prospective monitoring series from 14 December 2026 onward. Later reports must append new evidence; they must not rewrite this baseline.

The experimental draw alternatives on `research/draw-mathematical-alternatives` are not production models and have not passed the required historical Track 1 comparison. The production champion remains unchanged.

## 2. Baseline at start

The latest available live-ledger evaluation snapshot was generated on 12 December 2026:

| Measure | Champion baseline |
|---|---:|
| Settled forecasts | 30 |
| Most-likely-outcome accuracy | 33.33% |
| Actual draw rate | 40.00% |
| Mean predicted draw probability | 25.65% |
| Log loss | 1.0452 |
| Brier score | 0.6302 |
| Ranked probability score | 0.1888 |

The 30-match sample is small. The difference between actual draw rate and mean predicted draw probability is a monitoring signal, not proof of a statistically established defect. Do not interpret the 33.33% accuracy as a complete measure of probability quality.

## 3. Prospective procedure

1. Use only the frozen champion registered in `config/model_registry.json`.
2. Run the official prospective workflow from `main`; do not manually write to or edit `prospective-ledger/ledger.sqlite`.
3. Forecast only fixtures passing the pipeline's data-quality, freshness, cross-source and minimum-lead-time gates.
4. Preserve each forecast's fixture key, kickoff, model version, prediction timestamp, data snapshot hash, H/D/A probabilities and scoreline outputs.
5. Never add, alter or delete a forecast retrospectively. Corrections to fixture status or results must use the documented ledger event/correction process.
6. After matches settle, evaluate the exact same forecast cohort and publish the run's `report.md`, `evaluation.json`, run JSON, forecast CSV and logs using the existing workflow.
7. Keep all draw experiments separate from the production ledger. No challenger is promoted by this monitoring report.

## 4. Draw-specific measurements

Every subsequent report must include:

- number of settled champion forecasts and actual draws;
- sum and mean of forecast draw probabilities over the same settled cohort;
- observed draw rate minus mean predicted draw probability (percentage-point gap);
- draw calibration by predeclared probability bins, with counts and observed frequencies;
- multiclass log loss, Brier score and ranked probability score;
- most-likely-outcome accuracy, clearly labelled as a secondary measure;
- confidence intervals and the exact statistical test used for any draw-underestimation alarm;
- data-quality exclusions, postponements, voids and pending forecasts.

Do not judge draw calibration by asking whether any individual draw probability exceeds 50%. A draw may be the most likely of the three outcomes while still having a probability below 50%.

Use the existing Stage 17 alarm definition and threshold (p < 0.01) unless a separately reviewed methodology report justifies a change. Do not repeatedly inspect and selectively change bins or thresholds after seeing results.

## 5. Fixture coverage at report creation

The published fixture calendar lists Hull City v Tottenham Hotspur for 14 December 2026 at 20:00 UTC. At report creation this fixture is inside the pipeline's 48-hour minimum-lead exclusion window and must not receive a retrospective forecast.

The next listed Premier League round begins on 19 December 2026. The official workflow's configured horizon is seven days and its minimum lead time is 48 hours. The pipeline, not this report, decides which fixtures pass its live data and timing gates.

## 6. Status and limitations

- **Monitoring protocol:** established by this report.
- **New prospective forecasts from 14 December onward:** not yet confirmed by a post-start workflow run.
- **Draw-model fix:** not demonstrated.
- **Production champion:** unchanged and frozen.
- **Next evidence review:** after each settlement batch; formal model-comparison decisions remain subject to the repository's 300-paired-settled-fixture evidence gate and human review.

## 7. Audit links

- Operations and workflow instructions: [docs/OPERATIONS.md](../docs/OPERATIONS.md)
- Prospective settlement rules: [docs/PROSPECTIVE_EVALUATION.md](../docs/PROSPECTIVE_EVALUATION.md)
- Live ledger and run reports: [prospective-ledger branch](https://github.com/gopolang-453/alea/tree/prospective-ledger)
- Draw research: [research/draw-mathematical-alternatives branch](https://github.com/gopolang-453/alea/tree/research/draw-mathematical-alternatives)

---
This report records the baseline and procedure only. It contains no fabricated match predictions and does not substitute for the official forecast workflow.
