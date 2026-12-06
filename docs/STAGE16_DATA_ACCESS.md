# Stage 16 — data access for the information gap

Researched on 6 December 2026. Prices and terms change, so check them again before you buy anything. Section 10 of Stage 16 requires that "any new feature must pass chronological out-of-sample testing before it can become a production input". Nothing in this document is a production input yet.

## What ALEA is missing

ALEA uses results only (goals, dates and venue). Compared with the market, it has no shots or shots on target, no xG, injuries, line-ups or team news, transfers, full fixture congestion (cups and Europe), and no timestamped odds at its own decision time. Stage 15 (E15-13…18) found that the champion contains no detectable information beyond the early market. Closing the gap therefore needs new information, not more tuning.

## Sources

| Source | Covers | Cost | Licence / use | Update frequency and timestamps | Integration | Value for ALEA |
|---|---|---|---|---|---|---|
| Wikipedia club-season articles (now integrated) | PL, cup and European fixtures with date, kickoff time (GMT/BST) and score | Free | CC BY-SA 4.0; attribution required (implemented) | Community-edited, usually within hours; revision timestamps let a past state be reconstructed | Done (`stages/stage16/club_schedules.py`) | Kickoff evidence for R05 and full congestion. Played kickoffs agree with football-data.co.uk for 129/129 matches. |
| [football-data.org](https://www.football-data.org/pricing) | Fixtures with UTC kickoff and status (SCHEDULED/POSTPONED/…), results, squads; odds and statistics are add-ons | Free tier includes the PL (10 calls/min); paid plans €12–€199/mo; odds add-on €15/mo, statistics (shots) add-on €15/mo | Token required; the [free tier is non-commercial with attribution](https://endtime-instruments.org/free-datasets/d/football-data-org), no redistribution | Near-live; match `lastUpdated` timestamps ([coverage](https://www.football-data.org/coverage)) | Low (REST/JSON) | **Best next step for R05**: an independent, structured status and kickoff feed. The statistics add-on could supply shots for V14 if its licence allows model use. |
| [API-Football](https://www.api-football.com/pricing/) | Fixtures, injuries, line-ups, match statistics including SOT, pre-match odds | Free 100 requests/day with all endpoints; Pro $19, Ultra $29, Mega $39 per month | API terms give no licence to publish derived data; private model use only | Line-ups 20–40 min before kickoff; injuries every 4 h ([guide](https://www.api-football.com/news/post/how-to-get-started-with-api-football-the-complete-beginners-guide)) | Medium | Injuries and line-ups are the largest missing signal. Line-ups arrive after ALEA's 48 h minimum lead, so they need a second, late forecast type. |
| [The Odds API](https://www.the-odds-api.com/) | Timestamped bookmaker odds | Free 500 credits/mo (current odds only); [historical 5-minute snapshots since June 2020](https://the-odds-api.com/historical-odds-data/) on paid plans from $30/mo; [10 credits per region per market](https://the-odds-api.com/liveapi/guides/v4/) | API terms; private use | Snapshot timestamps are recorded by the provider | Low | **Required for a valid paper trial**: odds observed at ALEA's decision time and at close. The free tier is enough for about 10 PL fixtures twice a week. |
| [odds-api.io](https://odds-api.io/historical-odds-api) | Historical odds including closing lines since Dec 2025 | From £49/mo | API terms | Timestamped | Low | Alternative closing-line source. |
| [football-data.co.uk](https://www.football-data.co.uk/notes.txt) | Results, shots, SOT, B365/Pinnacle early and closing odds | Free | [Personal/academic use only, no redistribution](https://www.football-data.co.uk/disclaimer.php) | Early odds Tue/Fri; files updated after each round | Done (private, local only) | Research only. Blocks V14 in production and keeps odds out of the public repository. |
| [TheStatsAPI](https://www.thestatsapi.com/terms) | Match statistics and xG | About $50/mo commercial | Commercial licence | Post-match | Medium | Possible licensed shots/xG source for V14. |
| Sportmonks | Fixtures, statistics, xG add-on, odds | From about €29/mo, xG extra | Commercial licence | Live | Medium | Possible all-in-one licensed source. |
| StatsBomb / Opta (Stats Perform) | Event data, xG, line-ups | Enterprise contracts | Commercial | Live | High | Out of budget. |
| FBref / Understat | xG, shots | Free to view | No data licence; automated collection not permitted | Post-match | — | Not usable. |
| Transfermarkt | Transfers, market values, injuries | Free to view | No API; terms forbid automated collection | — | — | Not usable. |
| Betfair Exchange API | Exchange prices and volumes | App key; account, fee and jurisdiction conditions not verified in Stage 16 | Betfair terms | Live, timestamped | Medium | A sharp market reference; unavailable in some jurisdictions. Check that it is legal where the owner lives before use. |

## Recommended order

1. **The Odds API, free tier.** Record pre-decision and closing 1X2 odds for each forecast fixture in the private paper-trial store. This is the only way to get a valid CLV and paper-betting record, and it costs nothing.
2. **football-data.org, free tier.** Add an independent kickoff and status source for R05, cross-checked against the Wikipedia club pages. Integration difficulty is low, and it needs only a GitHub secret (owner action).
3. **A licensed shot source** (football-data.org statistics add-on, €15/mo, or TheStatsAPI): this unblocks V14 if, and only if, its licence allows model training and the shadow comparison keeps showing a gain.
4. **API-Football free tier**: injuries and line-ups for research only, first as a chronological out-of-sample experiment (Stage 13 governance), not as a feature.

Every key goes into GitHub Actions secrets or a local `.env`. Nothing is committed. Odds and personal-use data stay in `data/private/` (git-ignored) and only aggregates are published.

## Implementation status (continuation)

- The Odds API client and the automated paper trial are implemented. They are BLOCKED until the `ODDS_API_KEY` and `PAPER_TRIAL_KEY` secrets are set. Odds are kept only in the encrypted store and only aggregates are published.
- The football-data.org client is implemented. It is BLOCKED until `FOOTBALL_DATA_ORG_TOKEN` is set. Its data corroborates kickoff evidence but is not redistributed.
- A shot source for V14 is still unlicensed (BLOCKED).
