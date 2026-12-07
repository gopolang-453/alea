"""Kickoff timing evidence, forecast timing gate and settlement-time
verification (Stage 16, R05).

Sources and what they are allowed to mean:
  * OpenFootball fixture list (CC0): the original listing. A listed time is
    ``listing``; a missing time (ALEA substitutes 15:00) is
    ``placeholder_listing``. The 2026-27 file is not maintained after
    September 2026, so its times are treated as placeholders for gating.
  * Wikipedia club-season articles (CC BY-SA): a listed date/time per club
    (``listing``) and, once a score is entered, the kickoff of record
    (``played``). Each league match has up to two independent pages.

Nothing here observes a referee's whistle. ``played`` is the scheduled time at
which a result was recorded. That is the strongest public evidence available
without a licensed feed, and it is labelled as such.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from typing import Dict, Iterable, List, Optional, Tuple

from stages.stage1.live_sources import LONDON
from stages.stage16.club_schedules import SOURCE as WIKI_SOURCE, ClubPage, league_boxes

OPENFOOTBALL_SOURCE = "openfootball"
FDORG_SOURCE = "football-data.org"
# When no club page gives a time, the earliest plausible kickoff of a match
# listed on London date D is D-1 at 18:00 London (a Friday-night or
# Monday-to-Tuesday move). Observed 2026-27 moves: up to 19 h earlier (Sat
# 15:00 -> Fri 20:00) and 24 h (Wed 20:00 -> Tue 20:00). This is an
# ASSUMPTION; settlement-time verification against the kickoff of record is
# what actually confirms each forecast.
EARLIEST_MOVE_DAYS = 1
EARLIEST_MOVE_LOCAL_TIME = time(18, 0)


def match_id(season: str, home: str, away: str) -> str:
    return f"{season}|{home}|{away}"


@dataclass
class PageClaim:
    team: str
    title: str
    revid: int
    revision_timestamp: str
    kickoff_utc: Optional[datetime]
    status: str
    kickoff_basis: str
    score: Optional[Tuple[int, int]]
    source: str = WIKI_SOURCE   # "football-data.org" claims come from stages/stage16/footballdata_org.py


@dataclass
class KickoffEvidence:
    home: str
    away: str
    listing_kickoff_utc: Optional[datetime]
    listing_basis: str
    claims: List[PageClaim] = field(default_factory=list)

    # ------------------------------------------------------------ derived
    @property
    def timed_claims(self) -> List[PageClaim]:
        return [c for c in self.claims if c.kickoff_utc is not None]

    @property
    def status(self) -> str:
        statuses = {c.status for c in self.claims}
        for s in ("CANCELLED", "POSTPONED", "ABANDONED"):
            if s in statuses:
                return s
        if "PLAYED" in statuses:
            return "PLAYED"
        return "SCHEDULED"

    @property
    def status_agreed(self) -> bool:
        return len({c.status for c in self.claims}) <= 1

    @property
    def kickoff_agreed(self) -> bool:
        return len({c.kickoff_utc for c in self.timed_claims}) <= 1

    @property
    def played_kickoff_utc(self) -> Optional[datetime]:
        """Kickoff of record, only when every page that gives one agrees."""
        played = [c for c in self.claims if c.kickoff_basis == "played"]
        times = {c.kickoff_utc for c in played}
        if played and len(times) == 1 and all(c.status == "PLAYED" for c in self.claims):
            return next(iter(times))
        return None

    @property
    def source_kickoff_utc(self) -> Optional[datetime]:
        """Earliest time any club page gives (conservative)."""
        times = [c.kickoff_utc for c in self.timed_claims]
        return min(times) if times else None

    def earliest_plausible_kickoff(self) -> Tuple[Optional[datetime], str]:
        """Earliest kickoff consistent with all evidence, and the basis label."""
        candidates = [t for t in (self.listing_kickoff_utc, self.source_kickoff_utc) if t is not None]
        src = self.source_kickoff_utc
        if src is not None:
            if len(self.timed_claims) >= 2:
                basis = "wikipedia_club_agreed" if self.kickoff_agreed else "wikipedia_club_disagree"
            else:
                basis = "wikipedia_club_single"
            sources = {c.source for c in self.timed_claims}
            if sources == {FDORG_SOURCE}:
                basis = "fdorg_single"
            elif FDORG_SOURCE in sources and self.kickoff_agreed:
                basis += "+fdorg_agreed"
            if self.listing_kickoff_utc is not None and self.listing_kickoff_utc < src:
                basis += "+listing_earlier"
            return min(candidates), basis
        if self.listing_kickoff_utc is None:
            return None, "none"
        day = self.listing_kickoff_utc.astimezone(LONDON).date() - timedelta(days=EARLIEST_MOVE_DAYS)
        bound = datetime.combine(day, EARLIEST_MOVE_LOCAL_TIME, tzinfo=LONDON).astimezone(timezone.utc)
        return min(bound, self.listing_kickoff_utc), "listing_window_assumption"

    def snapshot(self) -> dict:
        """The schedule known at forecast time, stored in the v2 payload."""
        earliest, basis = self.earliest_plausible_kickoff()
        return {
            "listing": {"source": OPENFOOTBALL_SOURCE, "kickoff_utc": _iso(self.listing_kickoff_utc),
                        "kickoff_basis": self.listing_basis},
            "club_pages": [{"source": c.source, "title": c.title, "revid": c.revid,
                            "revision_timestamp": c.revision_timestamp, "kickoff_utc": _iso(c.kickoff_utc),
                            "kickoff_basis": c.kickoff_basis, "status": c.status} for c in self.claims
                           if c.source != FDORG_SOURCE],
            "independent_sources": sorted({c.source for c in self.claims if c.source == FDORG_SOURCE}),
            "earliest_plausible_kickoff_utc": _iso(earliest),
            "timing_basis": basis,
            "status": self.status,
            "kickoff_agreed": self.kickoff_agreed,
        }


def _iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.astimezone(timezone.utc).isoformat() if dt is not None else None


def build_evidence(fixtures, pages: Iterable[ClubPage], *, now: Optional[datetime] = None,
                   placeholder_times: Iterable[bool] = ()) -> Tuple[Dict[Tuple[str, str], KickoffEvidence], List[str]]:
    """Kickoff evidence for every fixture in ``fixtures`` (OpenFootball frame).

    Pages whose revision is newer than ``now`` are refused (a backdated run
    must not use later edits). Returns (evidence by (home, away), warnings)."""
    warnings: List[str] = []
    teams = set(fixtures.home) | set(fixtures.away)
    placeholder = list(placeholder_times) or [False] * len(fixtures)
    evidence: Dict[Tuple[str, str], KickoffEvidence] = {}
    for row, ph in zip(fixtures.itertuples(), placeholder):
        ko = row.kickoff_utc.to_pydatetime() if hasattr(row.kickoff_utc, "to_pydatetime") else row.kickoff_utc
        evidence[(row.home, row.away)] = KickoffEvidence(
            row.home, row.away, ko, "placeholder_listing" if ph else "listing")
    for page in pages:
        rev_time = datetime.fromisoformat(page.revision_timestamp.replace("Z", "+00:00"))
        if now is not None and rev_time > now + timedelta(minutes=5):
            warnings.append(f"{page.title} revision {page.revid} is newer than the run time; ignored")
            continue
        for b in league_boxes(page, teams):
            ev = evidence.get((b.home, b.away))
            if ev is None:
                warnings.append(f"{page.title}: {b.home} v {b.away} is not in the fixture list")
                continue
            ev.claims.append(PageClaim(page.team, page.title, page.revid, page.revision_timestamp,
                                       b.kickoff_utc, b.status, b.kickoff_basis, b.score))
    return evidence, warnings


@dataclass(frozen=True)
class GateDecision:
    eligible: bool
    reason: str
    earliest_kickoff_utc: Optional[datetime]
    timing_basis: str


def forecast_gate(ev: KickoffEvidence, now: datetime, *, min_lead_hours: float,
                  require_source: bool = False) -> GateDecision:
    """May a forecast for this match be recorded at ``now``?

    * postponed / cancelled / abandoned / played -> no
    * no kickoff evidence at all -> no (timing unverifiable)
    * ``require_source`` and no club-page time -> no
    * the earliest plausible kickoff must be more than ``min_lead_hours`` away
    """
    earliest, basis = ev.earliest_plausible_kickoff()
    status = ev.status
    if status in ("POSTPONED", "CANCELLED", "ABANDONED"):
        return GateDecision(False, f"not_forecast_{status.lower()}", earliest, basis)
    if status == "PLAYED":
        return GateDecision(False, "already_played", earliest, basis)
    if earliest is None:
        return GateDecision(False, "timing_unverifiable", None, basis)
    if require_source and basis == "listing_window_assumption":
        return GateDecision(False, "timing_unverifiable_no_source_time", earliest, basis)
    if basis == "listing_window_assumption":
        # Lead counts from the listed kickoff (pre-Stage-16 protocol) and the
        # forecast must also precede the earliest plausible moved kickoff.
        if ev.listing_kickoff_utc - now <= timedelta(hours=min_lead_hours):
            return GateDecision(False, "too_close_to_kickoff", earliest, basis)
        if now >= earliest:
            return GateDecision(False, "after_earliest_plausible_kickoff", earliest, basis)
        return GateDecision(True, "eligible", earliest, basis)
    if earliest - now <= timedelta(hours=min_lead_hours):
        return GateDecision(False, "too_close_to_kickoff", earliest, basis)
    return GateDecision(True, "eligible", earliest, basis)


# Settlement gate (Stage 18). A Premier League match lasts about 112 minutes
# from kickoff to full time (90 + 15 half-time + stoppage). A score is only
# settled when the run is at least SETTLE_AFTER_KICKOFF after the LATEST
# plausible kickoff and the results page revision is at least
# SETTLE_REVISION_AFTER_KICKOFF after it, so an in-match edit of a live score
# can never become the permanent outcome. Deferral costs nothing: the next run
# settles the match.
SETTLE_AFTER_KICKOFF = timedelta(minutes=150)
SETTLE_REVISION_AFTER_KICKOFF = timedelta(minutes=120)


@dataclass
class SettlementDecision:
    allowed: bool
    reason: str
    latest_kickoff_utc: Optional[datetime]
    basis: str


def latest_plausible_kickoff(ev: Optional[KickoffEvidence],
                             recorded_kickoff: Optional[datetime]) -> Tuple[Optional[datetime], str]:
    """Latest kickoff consistent with the evidence (conservative for settlement).

    The agreed kickoff of record wins. Otherwise the latest time any page or
    source gives. Without page times, the later of the listing and the kickoff
    stored with the forecast.
    """
    if ev is not None and ev.played_kickoff_utc is not None:
        return ev.played_kickoff_utc, "kickoff_of_record"
    if ev is not None and ev.timed_claims:
        return max(c.kickoff_utc for c in ev.timed_claims), "latest_source_time"
    times = [t for t in ((ev.listing_kickoff_utc if ev is not None else None), recorded_kickoff) if t is not None]
    if not times:
        return None, "none"
    return max(times), "latest_listing_or_recorded"


def settlement_gate(ev: Optional[KickoffEvidence], recorded_kickoff: Optional[datetime], now: datetime,
                    revision_time: Optional[datetime]) -> SettlementDecision:
    """May an observed score for this match be settled at ``now``?"""
    if ev is not None and ev.status in ("POSTPONED", "CANCELLED", "ABANDONED"):
        return SettlementDecision(False, f"settlement_blocked_{ev.status.lower()}", None, "status")
    latest, basis = latest_plausible_kickoff(ev, recorded_kickoff)
    if latest is None:
        return SettlementDecision(False, "settlement_blocked_no_kickoff", None, basis)
    if now < latest + SETTLE_AFTER_KICKOFF:
        return SettlementDecision(False, "settlement_deferred_match_may_be_in_progress", latest, basis)
    if revision_time is None:
        return SettlementDecision(False, "settlement_deferred_no_revision_time", latest, basis)
    if revision_time < latest + SETTLE_REVISION_AFTER_KICKOFF:
        return SettlementDecision(False, "settlement_deferred_revision_before_full_time", latest, basis)
    return SettlementDecision(True, "settle", latest, basis)


def timing_verdict(predicted_at: datetime, ev: Optional[KickoffEvidence]) -> dict:
    """Settlement-time check of one recorded forecast against the kickoff of record."""
    if ev is None:
        return {"verdict": "unverified", "reason": "fixture not in current list"}
    played = ev.played_kickoff_utc
    if played is None:
        if any(c.kickoff_basis == "played" for c in ev.claims):
            return {"verdict": "unverified", "reason": "club pages disagree on the kickoff of record"}
        return {"verdict": "unverified", "reason": "no kickoff of record yet"}
    lead = (played - predicted_at).total_seconds() / 3600
    return {"verdict": "verified" if lead > 0 else "violated", "kickoff_of_record_utc": played.isoformat(),
            "lead_hours": round(lead, 2), "pages": [f"{c.title}@{c.revid}" for c in ev.claims]}


def record_observations(ledger, season: str, evidence: Dict[Tuple[str, str], KickoffEvidence], now: datetime,
                        run_id: str) -> int:
    """Append changed schedule observations (one per source/page) to the ledger."""
    added = 0
    for (home, away), ev in evidence.items():
        mid = match_id(season, home, away)
        added += ledger.record_schedule_observation(
            match_id=mid, observed_at=now, source=OPENFOOTBALL_SOURCE, kickoff_utc=ev.listing_kickoff_utc,
            kickoff_basis=ev.listing_basis, status="SCHEDULED", run_id=run_id)
        for c in ev.claims:
            if c.source == FDORG_SOURCE:
                continue  # football-data.org terms: no redistribution; it only gates (basis label shows it)
            added += ledger.record_schedule_observation(
                match_id=mid, observed_at=now, source=c.source, source_detail=c.title,
                source_ref=str(c.revid), kickoff_utc=c.kickoff_utc, kickoff_basis=c.kickoff_basis,
                status=c.status, run_id=run_id)
    return added


def derive_events(ledger, season: str, evidence: Dict[Tuple[str, str], KickoffEvidence], now: datetime,
                  run_id: str) -> List[dict]:
    """Append POSTPONED / CANCELLED / RESCHEDULED events for recorded forecasts.

    * A kickoff (of record, or agreed listing) that differs from the forecast's
      recorded kickoff -> RESCHEDULED with the new time. The existing
      ``fixture_status`` rule then voids the forecast if the new kickoff is at
      or before the forecast time.
    * POSTPONED / CANCELLED only when every page that mentions the match agrees.
    * Disagreements are logged as data-quality issues and produce no event.
    """
    from stages.stage9.prospective_ledger import match_identity

    out = []
    for pred in ledger.predictions():
        s, home, away = match_identity(pred["fixture_key"])
        if s != season:
            continue
        ev = evidence.get((home, away))
        if ev is None or not ev.claims:
            continue
        key = pred["fixture_key"]
        if not ev.status_agreed:
            ledger.log_issue("warning", "schedule_status_disagreement",
                             f"club pages disagree: {[(c.title, c.status) for c in ev.claims]}",
                             fixture_key=key, run_id=run_id, at=now)
            continue
        if ev.status in ("POSTPONED", "CANCELLED"):
            if ledger.record_event(key, ev.status, recorded_at=now, source=WIKI_SOURCE,
                                   detail=f"club-season article(s) mark the match {ev.status.lower()}"):
                out.append({"fixture_key": key, "event": ev.status})
            continue
        if not ev.kickoff_agreed:
            ledger.log_issue("warning", "schedule_kickoff_disagreement",
                             f"club pages disagree: {[(c.title, _iso(c.kickoff_utc)) for c in ev.claims]}",
                             fixture_key=key, run_id=run_id, at=now)
            continue
        new_ko = ev.played_kickoff_utc or ev.source_kickoff_utc
        if new_ko is None:
            continue
        recorded = datetime.fromisoformat(pred["kickoff_at"])
        latest = [e for e in ledger.events(key) if e["event_type"] == "RESCHEDULED"]
        current = datetime.fromisoformat(latest[-1]["new_kickoff_at"]) if latest else recorded
        if abs((new_ko - current).total_seconds()) < 60:
            continue
        kind = "kickoff of record" if ev.played_kickoff_utc else "listed kickoff"
        if ledger.record_event(key, "RESCHEDULED", recorded_at=now, source=WIKI_SOURCE, new_kickoff_at=new_ko,
                               detail=f"{kind} per Wikipedia club-season articles differs from the "
                                      f"kickoff recorded with the forecast ({recorded.isoformat()})"):
            out.append({"fixture_key": key, "event": "RESCHEDULED", "new_kickoff_at": new_ko.isoformat(),
                        "basis": kind})
    return out
