# ALEA prospective forecast report

Generated: 2026-12-02T01:22:12.355311+00:00  
Champion: `alea-dc-v2.4.1`  
Ledger fingerprint (champion forecasts): `b186a18b42d3f2180193b346b586466365888a265753d374c4574af86507d52a`

## This run

- Run id: `20261202T012212Z`
- Status: **ok**
- forecasts recorded: 10
- forecasts already in ledger: 0
- challenger forecasts recorded: 20
- outcomes settled: 11
- too close to kickoff: 9
- Results from Wikipedia, '2026–27 Premier League' (revision 1389111670), CC BY-SA 4.0, https://en.wikipedia.org/w/index.php?oldid=1389111670

### Forecasts in this window

| Kickoff (listed, UTC) | Home | Away | H | D | A | Status |
|---|---|---|---|---|---|---|
| 2026-12-05T15:00 | tottenham | arsenal | 0.192 | 0.253 | 0.555 | recorded |
| 2026-12-05T15:00 | manchester united | coventry city | 0.586 | 0.215 | 0.199 | recorded |
| 2026-12-05T15:00 | leeds united | ipswich town | 0.637 | 0.209 | 0.154 | recorded |
| 2026-12-05T15:00 | newcastle united | sunderland | 0.538 | 0.260 | 0.202 | recorded |
| 2026-12-05T15:00 | chelsea | liverpool | 0.330 | 0.242 | 0.427 | recorded |
| 2026-12-05T15:00 | brentford | manchester city | 0.289 | 0.248 | 0.463 | recorded |
| 2026-12-05T15:00 | bournemouth | hull city | 0.397 | 0.285 | 0.318 | recorded |
| 2026-12-05T15:00 | aston villa | crystal palace | 0.550 | 0.237 | 0.213 | recorded |
| 2026-12-05T15:00 | nottingham forest | brighton and hove albion | 0.325 | 0.275 | 0.400 | recorded |
| 2026-12-05T15:00 | everton | fulham | 0.390 | 0.306 | 0.304 | recorded |

## Ledger summary

- Champion forecasts: 30 (challenger rows: 60)
- By status: pending 19, settled 11
- Scored (settled, champion version): 11

## Champion performance (settled forecasts only)

| Metric | Value | 95% CI (ISO-week block bootstrap) |
|---|---|---|
| log_loss | 1.0696 | [0.6387, 1.1127] |
| brier | 0.6505 | [0.3347, 0.6821] |
| rps | 0.2249 | [0.1430, 0.2331] |
| accuracy | 0.2727 | [0.2000, 1.0000] |

n = 11, week blocks = 2, mean p(draw) 0.261 vs draw rate 0.273

## Registered challengers (paired, settled fixtures)

| Challenger | n paired | LL diff | LL diff 95% CI | Brier diff | RPS diff | Decision |
|---|---|---|---|---|---|---|
| elo_ordered_logit | 11 | +0.0607 | [-0.0274, 0.0695] | +0.0449 | +0.0199 | insufficient data (11 of 300 paired settled fixtures) |
| dc_elo_equal_average | 11 | +0.0286 | [-0.0138, 0.0328] | +0.0212 | +0.0094 | insufficient data (11 of 300 paired settled fixtures) |

Differences are challenger minus champion; negative favours the challenger.

## Outstanding forecasts

| Fixture | Kickoff (listed) | Status | Note |
|---|---|---|---|
| 2026-12-02 aston villa v everton | 2026-12-02T20:00 | pending |  |
| 2026-12-02 bournemouth v brighton and hove albion | 2026-12-02T20:00 | pending |  |
| 2026-12-02 brentford v arsenal | 2026-12-02T20:00 | pending |  |
| 2026-12-02 chelsea v crystal palace | 2026-12-02T20:00 | pending |  |
| 2026-12-02 hull city v nottingham forest | 2026-12-02T20:00 | pending |  |
| 2026-12-02 liverpool v sunderland | 2026-12-02T20:00 | pending |  |
| 2026-12-02 manchester city v leeds united | 2026-12-02T20:00 | pending |  |
| 2026-12-02 newcastle united v manchester united | 2026-12-02T20:00 | pending |  |
| 2026-12-02 tottenham v fulham | 2026-12-02T20:00 | pending |  |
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
| 2026-12-02 coventry city v ipswich town | 0.528 | 0.221 | 0.252 | 2-0 | H |

## Data-quality issues

None recorded.

## Data sources and licences

- Forecast probabilities: ALEA model output.
- Match results: Wikipedia contributors, "2026–27 Premier League" (the revision used by each run is recorded in `runs/` and in the ledger), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Result observations redistributed in this ledger remain under CC BY-SA 4.0.
- Fixtures and historical results: [OpenFootball football.json](https://github.com/openfootball/football.json), CC0 1.0.
- Licensing assessment: `docs/DATA_SOURCES_AND_LICENSING.md` (not legal advice).
