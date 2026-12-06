"""Kickoff evidence from Wikipedia club-season articles (Stage 16, R05).

Every Premier League club has a "<season> <club> season" article whose
``{{Football box}}`` templates list each competitive match with its date,
kickoff time (labelled GMT or BST), opponent and - once played - the score.
The articles are CC BY-SA 4.0, like the results matrix ALEA already uses, so
the extracted facts can be stored in the public ledger with attribution.

Each Premier League match appears in two articles (home and away club). The
two are independent edits; they are compared and a disagreement is reported,
never silently resolved.

What a timestamp means (``kickoff_basis``):
  * ``played``  - the box has a score: the kickoff of record at which the match
                  was played. It is the scheduled time, not a measured whistle.
  * ``listing`` - an unplayed match with a listed date and time.
  * ``listing_date_only`` - a listed date without a time.
Status: SCHEDULED, PLAYED, POSTPONED, CANCELLED, ABANDONED.

Wikipedia is volunteer-edited. Each observation stores the revision id so it
can be audited, and the revision timestamp so a backdated run cannot use an
edit made after the run time.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from stages.stage1.data_store import canonical_team
from stages.stage1.live_sources import LONDON, SourceError, USER_AGENT, WIKIPEDIA_API

CLUB_ARTICLES = {
    "arsenal": "Arsenal F.C.", "aston villa": "Aston Villa F.C.", "bournemouth": "AFC Bournemouth",
    "brentford": "Brentford F.C.", "brighton and hove albion": "Brighton & Hove Albion F.C.",
    "chelsea": "Chelsea F.C.", "coventry city": "Coventry City F.C.", "crystal palace": "Crystal Palace F.C.",
    "everton": "Everton F.C.", "fulham": "Fulham F.C.", "hull city": "Hull City A.F.C.",
    "ipswich town": "Ipswich Town F.C.", "leeds united": "Leeds United F.C.", "liverpool": "Liverpool F.C.",
    "manchester city": "Manchester City F.C.", "manchester united": "Manchester United F.C.",
    "newcastle united": "Newcastle United F.C.", "nottingham forest": "Nottingham Forest F.C.",
    "sunderland": "Sunderland A.F.C.", "tottenham": "Tottenham Hotspur F.C.",
    # Clubs of other seasons (used only if they appear in a fixture list)
    "west ham united": "West Ham United F.C.", "wolverhampton": "Wolverhampton Wanderers F.C.",
    "burnley": "Burnley F.C.", "leicester city": "Leicester City F.C.", "southampton": "Southampton F.C.",
}
SOURCE = "wikipedia_club"
_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], start=1)}
_BOX = re.compile(r"\{\{\s*[Ff]ootball ?box(?: collapsible)?\s*\n(.*?)\n\}\}", re.S)
_HEADING = re.compile(r"^(=+)\s*([^=\n]+?)\s*\1\s*$", re.M)
_SCORE = re.compile(r"(\d+)\s*[–\-−]\s*(\d+)")


def season_article(season: str, team: str) -> str:
    """'2026-27' + 'arsenal' -> '2026–27 Arsenal F.C. season'."""
    if team not in CLUB_ARTICLES:
        raise SourceError(f"no club-season article mapping for {team!r}")
    start, end = season.split("-")
    return f"{start}–{end} {CLUB_ARTICLES[team]} season"


@dataclass(frozen=True)
class ClubBox:
    competition: str
    home: str
    away: str
    date: str                     # ISO date (London)
    time: Optional[str]           # HH:MM London local, or None
    zone_label: Optional[str]     # GMT / BST as written
    kickoff_utc: Optional[datetime]
    status: str
    kickoff_basis: str
    score: Optional[Tuple[int, int]]
    warnings: Tuple[str, ...] = ()


@dataclass
class ClubPage:
    team: str
    title: str
    revid: int
    revision_timestamp: str
    boxes: List[ClubBox] = field(default_factory=list)
    unparsed: List[str] = field(default_factory=list)


def _field(box: str, name: str) -> str:
    m = re.search(rf"^\|\s*{name}\s*=\s*(.*?)(?=^\|\s*\w+\s*=|\Z)", box, re.M | re.S)
    return m.group(1).strip() if m else ""


def _display(text: str) -> str:
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    m = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", text)
    if m:
        return (m.group(2) or m.group(1)).strip()
    return re.sub(r"<[^>]+>", "", text).strip()


def _parse_date(text: str) -> Optional[str]:
    m = re.search(r"[Ss]tart date\|(\d{4})\|(\d{1,2})\|(\d{1,2})", text)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text)
    if m and m.group(2).lower() in _MONTHS:
        return f"{int(m.group(3)):04d}-{_MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", text)
    if m and m.group(1).lower() in _MONTHS:
        return f"{int(m.group(3)):04d}-{_MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    return None


def _competition_at(headings: List[Tuple[int, int, str]], pos: int) -> str:
    """Nearest preceding level-2/3 heading (e.g. 'Premier League', 'FA Cup')."""
    best = ""
    for start, level, text in headings:
        if start > pos:
            break
        if level in (2, 3):
            best = text
    return best


def parse_club_page(wikitext: str, *, team: str, title: str, revid: int, revision_timestamp: str) -> ClubPage:
    page = ClubPage(team=team, title=title, revid=int(revid), revision_timestamp=revision_timestamp)
    headings = [(m.start(), len(m.group(1)), m.group(2).strip()) for m in _HEADING.finditer(wikitext)]
    for m in _BOX.finditer(wikitext):
        body = m.group(1)
        competition = _competition_at(headings, m.start())
        t1, t2 = _display(_field(body, "team1")), _display(_field(body, "team2"))
        date_txt, time_txt, score_txt = _field(body, "date"), _field(body, "time"), _field(body, "score")
        result_txt = _field(body, "result")
        day = _parse_date(date_txt)
        if not t1 or not t2 or day is None:
            page.unparsed.append(f"{competition}: {t1!r} v {t2!r} date {date_txt!r}")
            continue
        home, away = canonical_team(t1), canonical_team(t2)
        warnings: List[str] = []
        tm = re.search(r"(\d{1,2})[:.](\d{2})", time_txt)
        zone = re.search(r"\b(GMT|BST)\b", time_txt)
        kickoff = None
        hhmm = None
        if tm:
            hhmm = f"{int(tm.group(1)):02d}:{tm.group(2)}"
            local = datetime.fromisoformat(f"{day}T{hhmm}").replace(tzinfo=LONDON)
            kickoff = local.astimezone(timezone.utc)
            expected = "BST" if local.dst() else "GMT"
            if zone and zone.group(1) != expected:
                warnings.append(f"time labelled {zone.group(1)} but London is on {expected} on {day}")
        low = f"{score_txt} {result_txt} {time_txt}".lower()
        sc = _SCORE.search(re.sub(r"\{\{[^{}]*\}\}", "", score_txt))
        if "postpon" in low or re.search(r"\bp\s*[–\-]\s*p\b", low):
            status = "POSTPONED"
        elif "cancel" in low:
            status = "CANCELLED"
        elif "abandon" in low or re.search(r"\ba\s*[–\-]\s*a\b", low):
            status = "ABANDONED"
        elif sc:
            status = "PLAYED"
        else:
            status = "SCHEDULED"
        if status == "PLAYED":
            basis = "played" if kickoff is not None else "listing_date_only"
        else:
            basis = "listing" if kickoff is not None else "listing_date_only"
        page.boxes.append(ClubBox(
            competition=competition, home=home, away=away, date=day, time=hhmm,
            zone_label=zone.group(1) if zone else None, kickoff_utc=kickoff, status=status,
            kickoff_basis=basis, score=(int(sc.group(1)), int(sc.group(2))) if sc and status == "PLAYED" else None,
            warnings=tuple(warnings)))
    return page


def league_boxes(page: ClubPage, teams: set) -> List[ClubBox]:
    """Premier League boxes involving this club and another league club.

    An article can contain the same box twice (e.g. a duplicated section).
    Identical copies are collapsed; copies that disagree are all kept so the
    caller sees the conflict."""
    out: List[ClubBox] = []
    for b in page.boxes:
        if (b.competition.lower() == "premier league" and b.home in teams and b.away in teams
                and page.team in (b.home, b.away) and b not in out):
            out.append(b)
    return out


def fetch_club_snapshots(season: str, teams, *, session=None, timeout: float = 30.0, batch: int = 5) -> dict:
    """Latest revision of every club-season article (MediaWiki API, no key)."""
    import requests

    http = session or requests.Session()
    titles = {season_article(season, t): t for t in sorted(teams)}
    pages = []
    names = list(titles)
    for i in range(0, len(names), batch):
        response = http.get(WIKIPEDIA_API, params={
            "action": "query", "prop": "revisions", "titles": "|".join(names[i:i + batch]),
            "rvprop": "ids|timestamp|content", "rvslots": "main", "format": "json", "formatversion": "2",
            "maxlag": "5"}, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        if response.status_code != 200:
            raise SourceError(f"Wikipedia API HTTP {response.status_code}")
        for p in response.json()["query"]["pages"]:
            if p.get("missing"):
                raise SourceError(f"club-season article missing: {p.get('title')}")
            rev = p["revisions"][0]
            pages.append({"team": titles[p["title"]], "title": p["title"], "revid": rev["revid"],
                          "timestamp": rev["timestamp"], "wikitext": rev["slots"]["main"]["content"]})
    return {"season": season, "fetched_at": datetime.now(timezone.utc).isoformat(), "pages": pages,
            "licence": "CC BY-SA 4.0 (Wikipedia contributors)"}


def load_club_snapshots(path: str | Path) -> List[ClubPage]:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        return [parse_club_page(p["wikitext"], team=p["team"], title=p["title"], revid=p["revid"],
                                revision_timestamp=p["timestamp"]) for p in doc["pages"]]
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        raise SourceError(f"cannot read club-schedule snapshot {path}: {exc}") from exc
