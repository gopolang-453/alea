# ALEA market information gap report (Stage 15)

Question: why is the champion's log-loss worse than the bookmaker market's, and how much of that gap is a fair comparison?

Code: `experiments/stage15/exp_market_devig.py`, `exp_stack.py`, `exp_baseline_tables.py`. Output: `results/stage15/market_devig.json`, `stack_V00.json`, `baseline_tables.json`.

## 1. Timing of the market benchmark (ALEA-A06)

The [football-data notes](https://www.football-data.co.uk/notes.txt) say that odds in the non-"C" columns for weekend games are "collected Friday afternoons, and on Tuesday afternoons for midweek games". The "C" columns are closing odds.

ALEA forecasts are produced on Tuesdays and Fridays, nominally at 06:00 UTC, and the ledger shows every one was committed **at least 85.6 h before kickoff**. Closing odds therefore contain information (team news, line-ups, late injuries, market flow) that ALEA could not have had. Comparing against closing odds alone overstates the gap. Stage 14's concern is correct, and the earlier comparison must be read with this caveat.

## 2. Gap by benchmark (1,140 fixtures, 11 Aug 2023 to 24 May 2026, week-block CI)

| Benchmark | Market LL | Champion − market |
|---|---:|---|
| B365 closing, Shin (committed Stage 9 number) | 0.9595 | +0.0222 [+0.0124, +0.0324] |
| B365 early (Fri/Tue), Shin | 0.9657 | **+0.0160 [+0.0068, +0.0251]** |
| Market average, closing | — | +0.0223 |
| Pinnacle closing (n=970) | 0.9443 | +0.0218 |
| Pinnacle early (n=970) | — | +0.0165 |

About 28% of the published gap is attributable to timing. **The champion remains significantly worse than the market even at the earlier, fairer timing.** The early odds are still collected up to about 3 days after ALEA's forecast time, so the true like-for-like gap may be somewhat smaller. No odds snapshot at ALEA's exact forecast time is available to settle this (blocked: licensed time-stamped odds).

## 3. De-vig method does not matter (E15-04)

Proportional, Shin, power and odds-ratio de-vigging differ by at most 0.0008 in log-loss. Shin minus proportional: B365 closing −0.0006 [−0.0018, +0.0006]; Pinnacle closing −0.0005 [−0.0013, +0.0003]. **Shin is defensible but not demonstrably superior.** The conclusions are unchanged by the method.

## 4. Where the gap comes from

1. **It is not calibration.** On classwise ECE the two are similar (0.022 versus 0.022 over the overlap period), and recalibration layers do not help (`ALEA_CALIBRATION_REPORT.md`).
2. **It is resolution and information.** The market issues more extreme and better-ranked probabilities. ALEA's inputs are final scores only. The market additionally knows line-ups, injuries, suspensions, shot quality, managerial changes and transfer activity.
3. **The model adds nothing beyond the market (E15-16/18).** A chronological combination of model and early market performed no better than the early market recalibrated on its own: +0.0057 [−0.0005, +0.0119] in development and −0.0014 [−0.0077, +0.0050] on the holdout. Any information ALEA holds is already priced.
4. **Process-level information helps only slightly.** Adding shots on target (V14) reduces log-loss by about 0.004. That closes roughly a quarter of the early-market gap in development, and the gain is not confirmed on untouched data.

## 5. Information ALEA lacks, and its status

| Information | Expected value | Status |
|---|---|---|
| Shots / shots on target (football-data HS/HST) | Small (about 0.004 LL) | Data exists locally under a **personal-use licence only**, so production is blocked |
| xG | Probably larger than shots | Stage 4 scaffolding tested but not connected; **no licensed source** |
| Injuries, suspensions, line-ups | Likely the largest piece of the late-market information | Stage 5 scaffolding tested but not connected; **no licensed source** |
| Rest and congestion | Tested (E15-15) on PL fixtures only: **harmful**. Cup and European fixtures are missing | Needs a full-calendar fixtures source |
| Time-stamped odds at forecast time | Needed for a fair benchmark | **No licensed source** |

## 6. Conclusion

ALEA under-performs the bookmaker market by about 0.016 (against early odds) to 0.022 (against closing odds) in log-loss per match. The gap is statistically significant on 1,140 fixtures, and it is not hidden. It is a structural information gap, not a computational defect. It cannot be closed by tuning, calibration or a different de-vig method, all of which were tested. Material progress requires licensed information inputs.
