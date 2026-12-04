# ALEA prospective forecast report

Generated: 2026-12-04T14:10:34.892269+00:00  
Champion: `alea-dc-v2.4.1`  
Ledger fingerprint (champion forecasts): `b186a18b42d3f2180193b346b586466365888a265753d374c4574af86507d52a`

## This run

- Run id: `20261204T141034Z`
- Status: **ok**
- forecasts recorded: 0
- forecasts already in ledger: 0
- challenger forecasts recorded: 0
- outcomes settled: 9
- too close to kickoff: 10
- Results from Wikipedia, '2026–27 Premier League' (revision 1389479310), CC BY-SA 4.0, https://en.wikipedia.org/w/index.php?oldid=1389479310

## Ledger summary

- Champion forecasts: 30 (challenger rows: 60)
- By status: pending 10, settled 20
- Scored (settled, champion version): 20

## Champion performance (settled forecasts only)

| Metric | Value | 95% CI (ISO-week block bootstrap) |
|---|---|---|
| log_loss | 0.9917 | [0.8708, 1.1127] |
| brier | 0.5925 | [0.5028, 0.6821] |
| rps | 0.1820 | [0.1309, 0.2331] |
| accuracy | 0.4000 | [0.2000, 0.6000] |

n = 20, week blocks = 2, mean p(draw) 0.258 vs draw rate 0.350

## Registered challengers (paired, settled fixtures)

| Challenger | n paired | LL diff | LL diff 95% CI | Brier diff | RPS diff | Decision |
|---|---|---|---|---|---|---|
| elo_ordered_logit | 20 | +0.0568 | [0.0441, 0.0695] | +0.0413 | +0.0164 | insufficient data (20 of 300 paired settled fixtures) |
| dc_elo_equal_average | 20 | +0.0267 | [0.0206, 0.0328] | +0.0193 | +0.0076 | insufficient data (20 of 300 paired settled fixtures) |

Differences are challenger minus champion; negative favours the challenger.

## Outstanding forecasts

| Fixture | Kickoff (listed) | Status | Note |
|---|---|---|---|
| 2026-12-05 aston villa v crystal palace | 2026-12-05T15:00 | pending |  |
| 2026-12-05 bournemouth v hull city | 2026-12-05T15:00 | pending |  |
| 2026-12-05 brentford v manchester city | 2026-12-05T15:00 | pending |  |
| 2026-12-05 chelsea v liverpool | 2026-12-05T15:00 | pending |  |
| 2026-12-05 everton v fulham | 2026-12-05T15:00 | pending |  |
| 2026-12-05 leeds united v ipswich town | 2026-12-05T15:00 | pending |  |
| 2026-12-05 manchester united v coventry city | 2026-12-05T15:00 | pending |  |
| 2026-12-05 newcastle united v sunderland | 2026-12-05T15:00 | pending |  |
| 2026-12-05 nottingham forest v brighton and hove albion | 2026-12-05T15:00 | pending |  |
| 2026-12-05 tottenham v arsenal | 2026-12-05T15:00 | pending |  |

## Settled forecasts

| Fixture | H | D | A | Score | Outcome |
|---|---|---|---|---|---|
| 2026-11-28 arsenal v manchester city | 0.460 | 0.277 | 0.263 | 2-2 | D |
| 2026-11-28 brighton and hove albion v newcastle united | 0.503 | 0.240 | 0.257 | 0-1 | A |
| 2026-11-28 crystal palace v hull city | 0.297 | 0.309 | 0.394 | 2-3 | A |
| 2026-11-28 everton v liverpool | 0.253 | 0.270 | 0.478 | 1-1 | D |
| 2026-11-28 fulham v bournemouth | 0.374 | 0.280 | 0.347 | 1-2 | A |
| 2026-11-28 ipswich town v aston villa | 0.233 | 0.228 | 0.539 | 2-2 | D |
| 2026-11-28 leeds united v coventry city | 0.554 | 0.233 | 0.212 | 3-0 | H |
| 2026-11-28 manchester united v brentford | 0.399 | 0.251 | 0.350 | 0-4 | A |
| 2026-11-28 nottingham forest v chelsea | 0.362 | 0.267 | 0.370 | 3-2 | H |
| 2026-11-28 sunderland v tottenham | 0.354 | 0.295 | 0.350 | 0-2 | A |
| 2026-12-02 aston villa v everton | 0.484 | 0.273 | 0.243 | 2-1 | H |
| 2026-12-02 bournemouth v brighton and hove albion | 0.373 | 0.262 | 0.366 | 0-0 | D |
| 2026-12-02 brentford v arsenal | 0.234 | 0.267 | 0.499 | 1-1 | D |
| 2026-12-02 chelsea v crystal palace | 0.570 | 0.228 | 0.202 | 2-1 | H |
| 2026-12-02 coventry city v ipswich town | 0.528 | 0.221 | 0.252 | 2-0 | H |
| 2026-12-02 hull city v nottingham forest | 0.446 | 0.310 | 0.244 | 1-1 | D |
| 2026-12-02 liverpool v sunderland | 0.633 | 0.226 | 0.141 | 2-1 | H |
| 2026-12-02 manchester city v leeds united | 0.646 | 0.211 | 0.143 | 2-0 | H |
| 2026-12-02 newcastle united v manchester united | 0.463 | 0.241 | 0.297 | 2-1 | H |
| 2026-12-02 tottenham v fulham | 0.423 | 0.276 | 0.300 | 1-1 | D |

## Data-quality issues

None recorded.

## Data sources and licences

- Forecast probabilities: ALEA model output.
- Match results: Wikipedia contributors, "2026–27 Premier League" (the revision used by each run is recorded in `runs/` and in the ledger), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Result observations redistributed in this ledger remain under CC BY-SA 4.0.
- Fixtures and historical results: [OpenFootball football.json](https://github.com/openfootball/football.json), CC0 1.0.
- Licensing assessment: `docs/DATA_SOURCES_AND_LICENSING.md` (not legal advice).
