"""football-data.org v4 as a second, independent kickoff/status source (R05).

``GET https://api.football-data.org/v4/competitions/PL/matches?season=YYYY`` with
an ``X-Auth-Token`` header. The free tier covers the Premier League at 10 calls
a minute, for non-commercial use with attribution and no redistribution of raw
data. The token comes from ``FOOTBALL_DATA_ORG_TOKEN`` and is never logged.

Each match becomes a ``PageClaim`` beside the Wikipedia club-page claims, so the
existing conservative rules apply unchanged:

* the earliest plausible kickoff is the earliest time any source gives;
* a disagreement in kickoff or status blocks events and is logged;
* POSTPONED or CANCELLED stops the forecast;
* a played kickoff counts as "of record" only when every source agrees.

A record whose ``lastUpdated`` is later than the run time is refused, so a
backdated replay cannot see the future.
"""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from stages.stage1.data_store import canonical_team
from stages.stage16.fixture_timing import FDORG_SOURCE, KickoffEvidence, PageClaim

API = "https://api.football-data.org/v4/competitions/PL/matches"
STATUS = {"SCHEDULED": "SCHEDULED", "TIMED": "SCHEDULED", "IN_PLAY": "SCHEDULED", "PAUSED": "SCHEDULED",
          "LIVE": "SCHEDULED", "FINISHED": "PLAYED", "AWARDED": "PLAYED", "POSTPONED": "POSTPONED",
          "SUSPENDED": "POSTPONED", "CANCELLED": "CANCELLED"}


class FootballDataOrgError(RuntimeError):
    pass


def fetch(season_start_year: int, token: Optional[str] = None, timeout: int = 30) -> Dict[str, Any]:
    tok = token or os.environ.get("FOOTBALL_DATA_ORG_TOKEN")
    if not tok:
        raise FootballDataOrgError("FOOTBALL_DATA_ORG_TOKEN is not set (owner action: free registration)")
    req = urllib.request.Request(f"{API}?season={int(season_start_year)}",
                                 headers={"X-Auth-Token": tok, "User-Agent": "ALEA-prospective/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - fixed https host
            return json.loads(r.read().decode("utf-8"))
    except Exception as exc:
        raise FootballDataOrgError(f"football-data.org request failed: {type(exc).__name__}") from None


def _utc(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def add_claims(evidence: Dict[Tuple[str, str], KickoffEvidence], response: Dict[str, Any], *,
               now: datetime) -> List[str]:
    """Append one football-data.org claim per known fixture. Returns warnings."""
    warnings: List[str] = []
    for m in response.get("matches", []):
        try:
            home = canonical_team(m["homeTeam"]["name"])
            away = canonical_team(m["awayTeam"]["name"])
            status = STATUS[m["status"]]
            updated = m.get("lastUpdated")
            ko = _utc(m["utcDate"]) if m.get("utcDate") else None
        except (KeyError, TypeError, ValueError) as exc:
            warnings.append(f"football-data.org: unparseable match {m.get('id')} ({type(exc).__name__})")
            continue
        if not updated or _utc(updated) > now + timedelta(minutes=5):
            warnings.append(f"football-data.org match {m.get('id')}: lastUpdated missing or after run time; ignored")
            continue
        ev = evidence.get((home, away))
        if ev is None:
            warnings.append(f"football-data.org: {home} v {away} is not in the fixture list")
            continue
        score = None
        ft = (m.get("score") or {}).get("fullTime") or {}
        if status == "PLAYED" and ft.get("home") is not None:
            score = (int(ft["home"]), int(ft["away"]))
        # POSTPONED/CANCELLED carry no reliable time; a played match gives the kickoff of record.
        claim_ko = ko if status in ("SCHEDULED", "PLAYED") else None
        ev.claims.append(PageClaim(team="", title=FDORG_SOURCE, revid=int(m.get("id") or 0),
                                   revision_timestamp=updated, kickoff_utc=claim_ko, status=status,
                                   kickoff_basis="played" if status == "PLAYED" else "listing",
                                   score=score, source=FDORG_SOURCE))
    return warnings
