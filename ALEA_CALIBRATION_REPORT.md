# ALEA calibration report (Stage 15)

Scope: calibration of the frozen champion v2.4.1 on its own walk-forward forecasts, compared with the bookmaker market. All tested recalibration layers were evaluated chronologically (E15-13…E15-18 in `ALEA_EXPERIMENT_REGISTER.md`). No calibration layer was fitted on the rows used to evaluate it.

## 1. Metrics on identical fixtures

These figures come from `results/stage15/baseline_tables.json`. ECE (cw) is classwise ECE with 10 equal-width bins, averaged over H/D/A.

| Window | n | Model | Log-loss | Brier | ECE (cw) | mean pD | observed draw rate |
|---|---:|---|---:|---:|---:|---:|---:|
| Development 2020-09-12 to 2025-05-25 | 1,900 | Champion | 0.9796 | 0.5821 | 0.0100 | 0.232 | 0.228 |
| | | B365 closing (Shin) | 0.9521 | 0.5635 | 0.0191 | 0.233 | 0.228 |
| Holdout 2025-26 | 380 | Champion | 1.0274 | 0.6164 | 0.0543 | 0.244 | 0.274 |
| | | B365 closing (Shin) | 1.0137 | 0.6089 | 0.0405 | 0.243 | 0.274 |
| Market overlap 2023-08-11 to 2026-05-24 | 1,140 | Champion | 0.9817 | 0.5848 | 0.0224 | 0.230 | 0.245 |
| | | B365 closing (Shin) | 0.9595 | 0.5698 | 0.0220 | 0.231 | 0.245 |

The committed Stage 9 market report uses a different ECE: all three outcome probabilities pooled into one reliability diagram. On that definition it gives champion 0.0176 and market 0.0083 on the 1,140 fixtures; that figure was reproduced exactly. The two definitions must not be mixed. On the classwise definition the champion and the market are about equally calibrated. The market's advantage is in **resolution (sharpness)**, not calibration.

## 2. Class-level calibration (mean forecast vs observed frequency)

| Window | Home p / obs | Draw p / obs | Away p / obs |
|---|---|---|---|
| Development (1,900) | 0.429 / 0.432 | 0.233 / 0.228 | 0.339 / 0.340 |
| Holdout 2025-26 (380) | 0.424 / 0.426 | 0.244 / **0.274** | 0.332 / 0.300 |

In development the champion is well calibrated at the class level. In 2025-26, draws were under-forecast by about 3 percentage points and away wins over-forecast. The market made the same error (mean pD 0.243). This is a season-level deviation, not a defect peculiar to ALEA: over 380 matches, the standard error of an observed draw rate near 0.27 is about 0.023, so a 3-point gap is about 1.3 standard errors.

Draw-probability resolution in development is as follows. Forecasts with pD ≤ 0.20 were followed by a draw 14.9% of the time (n=363); 0.20–0.25 by 24.2% (n=851); 0.25–0.30 by 25.0% (n=601); and above 0.30 by 27.1% (n=85). The ordering is correct, but the spread is narrow.

**Draw recall is 0 for the champion and for the market alike.** The argmax outcome is almost never a draw, because pD rarely exceeds both pH and pA. This is a property of football outcome distributions, not a calibration failure. "The model never predicts draws" is therefore not, on its own, evidence of a defect (Stage 14 finding E).

## 3. Recalibration experiments (chronological, no evaluation-set fitting)

| Layer | Development diff vs champion | Holdout diff | Decision |
|---|---|---|---|
| Temperature (one scalar; final fitted value 0.973) | +0.0014 [−0.0005, +0.0032] | −0.0001 [−0.0009, +0.0007] | no gain |
| Full linear (6-parameter multinomial logistic) | +0.0072 [+0.0016, +0.0131] | −0.0008 [−0.0059, +0.0047] | worse (overfits) |
| Stage 9 temperature, as committed | — | 1.0271 vs 1.0274 | gated off, correctly |

Conclusion: the champion does not need a calibration layer, and none of the tested layers improves it reliably. Stage 9's decision to keep temperature scaling switched off is confirmed. The remaining gap to the market is a **lack of information** (resolution), which calibration cannot fix (see `ALEA_MARKET_INFORMATION_GAP_REPORT.md`).

## 4. Pooled reliability diagram (1,140 fixtures; reproduced from `results/stage9_market/champion_vs_market.md`)

| Bin | n (champion) | Champion mean p | Champion freq | Market mean p | Market freq |
|---|---:|---:|---:|---:|---:|
| 0.0–0.1 | 85 | 0.075 | 0.059 | 0.071 | 0.052 |
| 0.1–0.2 | 489 | 0.162 | 0.139 | 0.156 | 0.159 |
| 0.2–0.3 | 1,337 | 0.246 | 0.264 | 0.250 | 0.251 |
| 0.3–0.4 | 527 | 0.350 | 0.328 | 0.345 | 0.356 |
| 0.4–0.5 | 407 | 0.449 | 0.447 | 0.445 | 0.434 |
| 0.5–0.6 | 273 | 0.547 | 0.527 | 0.549 | 0.533 |
| 0.6–0.7 | 192 | 0.645 | 0.661 | 0.646 | 0.630 |
| 0.7–0.8 | 86 | 0.749 | 0.756 | 0.743 | 0.772 |
| 0.8–0.9 | 22 | 0.838 | 0.955 | 0.836 | 0.887 |

The champion issues fewer extreme probabilities than the market. For example, it puts 22 forecasts in the 0.8–0.9 bin against the market's 53, and 85 in the lowest bin against 135. Its 0.8–0.9 forecasts came true 95.5% of the time. This again points to under-confidence and lower resolution rather than miscalibration.
