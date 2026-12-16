# ALEA prospective forecast report

Generated: 2026-12-16T01:25:02.749152+00:00  
Champion: `alea-dc-v2.4.1`  
Ledger fingerprint (champion forecasts): `2da6eecae7fdba0d9b8cd71a8fd8316159babc2e2ac4f4d8b63237e17916be08`

## ALEA LIVE FORECAST REPORT

| Field | Value |
|---|---|
| Run timestamp (UTC) | 2026-12-16T01:25:02.749152+00:00 |
| Model version | `alea-dc-v2.4.1` (code `dfb26bc9f0d1`) |
| Run status | ok |
| Upcoming fixtures discovered (in horizon, unplayed) | 10 |
| Valid forecasts generated this run | 0 (already in ledger: 10) |
| Fixtures skipped | 0 |
| Pending settlements (forecast, no outcome yet) | 10 pending, 0 overdue (10 outstanding incl. postponed/void/conflict) |
| Newly settled | 1 |
| Settlement deferred | 0 |
| Settlement conflicts | 0 |
| Data-source warnings/errors logged this run | 1 (schedule_kickoff_disagreement) |
| Workflow | [run 49692477055](https://github.com/gopolang-453/alea/actions/runs/49692477055) (schedule, main) |
| Preserved ledger | [https://github.com/gopolang-453/alea/tree/prospective-ledger](https://github.com/gopolang-453/alea/tree/prospective-ledger) |

## This run

- Run id: `20261216T012502Z`
- Status: **ok**
- forecasts recorded: 0
- forecasts already in ledger: 10
- challenger forecasts recorded: 0
- outcomes settled: 1
- too close to kickoff: 0
- Results from Wikipedia, '2026–27 Premier League' (revision 1391538536), CC BY-SA 4.0, https://en.wikipedia.org/w/index.php?oldid=1391538536

### Forecasts in this window

| Kickoff (listed, UTC) | Home | Away | H | D | A | Status |
|---|---|---|---|---|---|---|
| 2026-12-19T15:00 | leeds united | fulham | 0.438 | 0.296 | 0.266 | already_in_ledger |
| 2026-12-19T15:00 | brighton and hove albion | ipswich town | 0.729 | 0.171 | 0.100 | already_in_ledger |
| 2026-12-19T15:00 | nottingham forest | everton | 0.418 | 0.303 | 0.279 | already_in_ledger |
| 2026-12-19T15:00 | brentford | newcastle united | 0.474 | 0.252 | 0.273 | already_in_ledger |
| 2026-12-19T15:00 | manchester city | hull city | 0.537 | 0.264 | 0.198 | already_in_ledger |
| 2026-12-19T15:00 | sunderland | crystal palace | 0.400 | 0.298 | 0.302 | already_in_ledger |
| 2026-12-19T15:00 | bournemouth | coventry city | 0.687 | 0.184 | 0.130 | already_in_ledger |
| 2026-12-19T15:00 | arsenal | manchester united | 0.677 | 0.204 | 0.119 | already_in_ledger |
| 2026-12-19T15:00 | liverpool | tottenham | 0.579 | 0.230 | 0.191 | already_in_ledger |
| 2026-12-19T15:00 | chelsea | aston villa | 0.450 | 0.241 | 0.308 | already_in_ledger |

## Ledger summary

- Champion forecasts: 50 (challenger rows: 120)
- By status: pending 10, settled 40
- Scored (settled, champion version): 40

## Champion performance (settled forecasts only)

| Metric | Value | 95% CI (ISO-week block bootstrap) |
|---|---|---|
| log_loss | 1.0146 | [0.9227, 1.1127] |
| brier | 0.6098 | [0.5485, 0.6821] |
| rps | 0.1836 | [0.1666, 0.2331] |
| accuracy | 0.4000 | [0.2000, 0.6000] |

n = 40, week blocks = 3, mean p(draw) 0.256 vs draw rate 0.375

## Registered challengers (paired, settled fixtures)

| Challenger | n paired | LL diff | LL diff 95% CI | Brier diff | RPS diff | Decision |
|---|---|---|---|---|---|---|
| elo_ordered_logit | 40 | +0.0689 | [0.0521, 0.0769] | +0.0512 | +0.0200 | insufficient data (40 of 300 paired settled fixtures) |
| dc_elo_equal_average | 40 | +0.0319 | [0.0250, 0.0350] | +0.0241 | +0.0093 | insufficient data (40 of 300 paired settled fixtures) |
| promoted_offset_d005_k10 | 10 | +0.0000 | n/a | n/a | +0.0000 | insufficient data (10 of 300 paired settled fixtures) |

Differences are challenger minus champion; negative favours the challenger.

## Outstanding forecasts

| Fixture | Kickoff (listed) | Status | Note |
|---|---|---|---|
| 2026-12-19 brentford v newcastle united | 2026-12-19T12:30 | pending |  |
| 2026-12-19 bournemouth v coventry city | 2026-12-19T15:00 | pending |  |
| 2026-12-19 leeds united v fulham | 2026-12-19T15:00 | pending |  |
| 2026-12-19 manchester city v hull city | 2026-12-19T15:00 | pending |  |
| 2026-12-19 sunderland v crystal palace | 2026-12-19T15:00 | pending |  |
| 2026-12-19 liverpool v tottenham | 2026-12-19T17:30 | pending |  |
| 2026-12-19 brighton and hove albion v ipswich town | 2026-12-20T14:00 | pending |  |
| 2026-12-19 nottingham forest v everton | 2026-12-20T14:00 | pending |  |
| 2026-12-19 arsenal v manchester united | 2026-12-20T16:30 | pending |  |
| 2026-12-19 chelsea v aston villa | 2026-12-21T20:00 | pending |  |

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
| 2026-12-05 aston villa v crystal palace | 0.550 | 0.237 | 0.213 | 3-3 | D |
| 2026-12-05 bournemouth v hull city | 0.397 | 0.285 | 0.318 | 0-2 | A |
| 2026-12-05 brentford v manchester city | 0.289 | 0.248 | 0.463 | 1-1 | D |
| 2026-12-05 chelsea v liverpool | 0.330 | 0.243 | 0.427 | 3-0 | H |
| 2026-12-05 everton v fulham | 0.390 | 0.306 | 0.304 | 2-2 | D |
| 2026-12-05 leeds united v ipswich town | 0.637 | 0.209 | 0.154 | 2-1 | H |
| 2026-12-05 manchester united v coventry city | 0.586 | 0.215 | 0.199 | 3-1 | H |
| 2026-12-05 newcastle united v sunderland | 0.538 | 0.260 | 0.202 | 0-1 | A |
| 2026-12-05 nottingham forest v brighton and hove albion | 0.325 | 0.275 | 0.400 | 0-0 | D |
| 2026-12-05 tottenham v arsenal | 0.192 | 0.253 | 0.555 | 1-1 | D |
| 2026-12-12 fulham v brentford | 0.330 | 0.279 | 0.392 | 0-2 | A |
| 2026-12-12 ipswich town v newcastle united | 0.226 | 0.229 | 0.545 | 0-3 | A |
| 2026-12-12 liverpool v leeds united | 0.559 | 0.242 | 0.199 | 0-0 | D |
| 2026-12-12 manchester city v chelsea | 0.623 | 0.208 | 0.170 | 3-3 | D |
| 2026-12-12 arsenal v bournemouth | 0.633 | 0.229 | 0.138 | 4-1 | H |
| 2026-12-12 brighton and hove albion v everton | 0.523 | 0.272 | 0.205 | 2-1 | H |
| 2026-12-12 sunderland v nottingham forest | 0.338 | 0.321 | 0.341 | 2-2 | D |
| 2026-12-12 coventry city v aston villa | 0.264 | 0.240 | 0.496 | 0-6 | A |
| 2026-12-12 crystal palace v manchester united | 0.353 | 0.257 | 0.389 | 2-1 | H |
| 2026-12-12 hull city v tottenham | 0.493 | 0.279 | 0.227 | 2-0 | H |

## Data-quality issues

| When | Severity | Code | Fixture | Detail |
|---|---|---|---|---|
| 2026-12-06T19:15 | warning | schedule_kickoff_disagreement | 2026-12-02 liverpool v sunderland | club pages disagree: [('2026–27 Liverpool F.C. season', '2026-12-02T19:30:00+00:00'), ('2026–27 Sunderland A.F.C. season', '2026-12-02T20:00 |
| 2026-12-11T22:12 | warning | schedule_kickoff_disagreement | 2026-12-02 liverpool v sunderland | club pages disagree: [('2026–27 Liverpool F.C. season', '2026-12-02T19:30:00+00:00'), ('2026–27 Sunderland A.F.C. season', '2026-12-02T20:00 |
| 2026-12-16T01:25 | warning | schedule_kickoff_disagreement | 2026-12-19 sunderland v crystal palace | club pages disagree: [('2026–27 Crystal Palace F.C. season', '2026-12-19T15:00:00+00:00'), ('2026–27 Sunderland A.F.C. season', '2026-12-20T |

## Fixture events

| Fixture | Event | Source | New kickoff | Detail |
|---|---|---|---|---|
| 2026-11-28 arsenal v manchester city | RESCHEDULED | wikipedia_club | 2026-11-29T16:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 brighton and hove albion v newcastle united | RESCHEDULED | wikipedia_club | 2026-11-29T14:05:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 crystal palace v hull city | RESCHEDULED | wikipedia_club | 2026-11-29T14:05:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 everton v liverpool | RESCHEDULED | wikipedia_club | 2026-11-29T12:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 fulham v bournemouth | RESCHEDULED | wikipedia_club | 2026-11-29T14:05:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 ipswich town v aston villa | RESCHEDULED | wikipedia_club | 2026-11-28T17:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 nottingham forest v chelsea | RESCHEDULED | wikipedia_club | 2026-11-27T20:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-11-28 sunderland v tottenham | RESCHEDULED | wikipedia_club | 2026-11-29T14:05:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-11-28T15:00:00+00:00) |
| 2026-12-02 aston villa v everton | RESCHEDULED | wikipedia_club | 2026-12-02T20:15:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 bournemouth v brighton and hove albion | RESCHEDULED | wikipedia_club | 2026-12-02T20:15:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 brentford v arsenal | RESCHEDULED | wikipedia_club | 2026-12-02T20:15:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 chelsea v crystal palace | RESCHEDULED | wikipedia_club | 2026-12-02T19:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 coventry city v ipswich town | RESCHEDULED | wikipedia_club | 2026-12-01T20:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 hull city v nottingham forest | RESCHEDULED | wikipedia_club | 2026-12-02T19:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 manchester city v leeds united | RESCHEDULED | wikipedia_club | 2026-12-02T19:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 newcastle united v manchester united | RESCHEDULED | wikipedia_club | 2026-12-02T20:15:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-02 tottenham v fulham | RESCHEDULED | wikipedia_club | 2026-12-03T20:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-02T20:00:00+00:00) |
| 2026-12-05 brentford v manchester city | RESCHEDULED | wikipedia_club | 2026-12-05T20:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |
| 2026-12-05 chelsea v liverpool | RESCHEDULED | wikipedia_club | 2026-12-05T12:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |
| 2026-12-05 everton v fulham | RESCHEDULED | wikipedia_club | 2026-12-06T14:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |
| 2026-12-05 manchester united v coventry city | RESCHEDULED | wikipedia_club | 2026-12-05T16:35:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |
| 2026-12-05 newcastle united v sunderland | RESCHEDULED | wikipedia_club | 2026-12-06T14:00:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |
| 2026-12-05 nottingham forest v brighton and hove albion | RESCHEDULED | wikipedia_club | 2026-12-05T17:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |
| 2026-12-05 tottenham v arsenal | RESCHEDULED | wikipedia_club | 2026-12-06T16:30:00+00:00 | kickoff of record per Wikipedia club-season articles differs from the kickoff recorded with the forecast (2026-12-05T15:00:00+00:00) |

## Data sources and licences

- Forecast probabilities: ALEA model output.
- Match results: Wikipedia contributors, "2026–27 Premier League" (the revision used by each run is recorded in `runs/` and in the ledger), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Result observations redistributed in this ledger remain under CC BY-SA 4.0.
- Fixtures and historical results: [OpenFootball football.json](https://github.com/openfootball/football.json), CC0 1.0.
- Licensing assessment: `docs/DATA_SOURCES_AND_LICENSING.md` (not legal advice).
