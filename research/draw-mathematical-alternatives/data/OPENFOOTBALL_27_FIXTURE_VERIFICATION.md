# Verification of 27 ambiguous 2025–26 score rows

**Verified:** 16 December 2026  
**Branch:** `research/draw-mathematical-alternatives`  
**Result:** 27 of 27 exact fixture identities and scores matched an independent season results archive.

## Evidence basis

The raw OpenFootball 2025–26 archive contains 27 rows with bare `[0,0]` arrays rather than the documented `score.ft` object. The complete season results archive at [2025/26 Premier League results: all 380 matches by date](https://bonuscodepoker.com/2025-26-premier-league-results) states that it lists all 380 full-time results and that scores and played dates follow the Premier League's official match record. Every one of the 27 raw fixture keys (date, home team, away team) was matched against that archive and listed as 0–0.

A separate season results source reports 27 goalless draws in 2025–26: [Statz.ai 2025/26 results](https://statz.ai/competitions/premier-league/fixtures?season=2025-2026). This corroborates the total count, while the dated archive provides the fixture-level mapping.

## Fixture-by-fixture evidence

| Raw index | Date | Home | Away | Verified score | Status |
|---:|---|---|---|---:|---|
| 1 | 2025-08-16 | Aston Villa FC | Newcastle United FC | 0–0 | VERIFIED |
| 7 | 2025-08-17 | Chelsea FC | Crystal Palace FC | 0–0 | VERIFIED |
| 25 | 2025-08-30 | Leeds United FC | Newcastle United FC | 0–0 | VERIFIED |
| 32 | 2025-09-13 | Crystal Palace FC | Sunderland AFC | 0–0 | VERIFIED |
| 33 | 2025-09-13 | Everton FC | Aston Villa FC | 0–0 | VERIFIED |
| 47 | 2025-09-21 | AFC Bournemouth | Newcastle United FC | 0–0 | VERIFIED |
| 106 | 2025-11-09 | Crystal Palace FC | Brighton & Hove Albion FC | 0–0 | VERIFIED |
| 141 | 2025-12-06 | AFC Bournemouth | Chelsea FC | 0–0 | VERIFIED |
| 162 | 2025-12-20 | Brighton & Hove Albion FC | Sunderland AFC | 0–0 | VERIFIED |
| 174 | 2025-12-27 | Burnley FC | Everton FC | 0–0 | VERIFIED |
| 187 | 2026-01-01 | Liverpool FC | Leeds United FC | 0–0 | VERIFIED |
| 188 | 2026-01-01 | Sunderland AFC | Manchester City FC | 0–0 | VERIFIED |
| 189 | 2026-01-01 | Brentford FC | Tottenham Hotspur FC | 0–0 | VERIFIED |
| 202 | 2026-01-07 | Crystal Palace FC | Aston Villa FC | 0–0 | VERIFIED |
| 209 | 2026-01-08 | Arsenal FC | Liverpool FC | 0–0 | VERIFIED |
| 216 | 2026-01-17 | Nottingham Forest FC | Arsenal FC | 0–0 | VERIFIED |
| 217 | 2026-01-18 | Wolverhampton Wanderers FC | Newcastle United FC | 0–0 | VERIFIED |
| 256 | 2026-02-11 | Nottingham Forest FC | Wolverhampton Wanderers FC | 0–0 | VERIFIED |
| 264 | 2026-02-21 | West Ham United FC | AFC Bournemouth | 0–0 | VERIFIED |
| 281 | 2026-03-03 | AFC Bournemouth | Brentford FC | 0–0 | VERIFIED |
| 292 | 2026-03-14 | Burnley FC | AFC Bournemouth | 0–0 | VERIFIED |
| 296 | 2026-03-15 | Crystal Palace FC | Leeds United FC | 0–0 | VERIFIED |
| 298 | 2026-03-15 | Nottingham Forest FC | Fulham FC | 0–0 | VERIFIED |
| 305 | 2026-03-21 | Leeds United FC | Brentford FC | 0–0 | VERIFIED |
| 319 | 2026-04-18 | Brentford FC | Fulham FC | 0–0 | VERIFIED |
| 328 | 2026-04-20 | Crystal Palace FC | West Ham United FC | 0–0 | VERIFIED |
| 350 | 2026-05-09 | Sunderland AFC | Manchester United FC | 0–0 | VERIFIED |

## Reconciliation implementation

The original raw JSON remains unchanged. The independently verified results are recorded in:

`research/draw-mathematical-alternatives/data/2025-26.verified_score_overrides.json`

Each record preserves the raw index, date, home/away team names, original `[0,0]` representation, verified full-time score, status and source URLs. The importer must consume this sidecar only after checking the fixture identity and original raw value exactly. A mismatch must fail closed; a row without an override must remain quarantined.

## Limitations

The primary archive is an independent results compilation that explicitly attributes its scores and played dates to the Premier League official match record; it is not itself the Premier League's match-centre API. The second source corroborates the 27-goalless-draw season total, not each individual fixture. If a later authoritative source contradicts any exact fixture, remove that override and quarantine the record pending resolution.

No database rebuild or full model evaluation is claimed by this evidence report.
