"""Decision-time odds capture for the paper trial (Stage 16 section 9).

Source: The Odds API v4 (https://the-odds-api.com/liveapi/guides/v4/),
``GET /v4/sports/soccer_epl/odds?regions=uk,eu&markets=h2h&oddsFormat=decimal``.
One call costs ``markets x regions`` credits (2 here). The free tier is 500 credits
a month. The key is read from the ``ODDS_API_KEY`` environment variable and is
never written to disk or logs.

Integrity rules:

* ``observed_at`` is the provider's own ``last_update`` for that bookmaker's
  h2h market, never our fetch time, and it must not be later than the fetch
  time (``recorded_at``). A price without a provider timestamp is dropped.
* A price is used only for a fixture that already has a champion forecast in
  the ledger, and only if the provider's ``commence_time`` agrees with the
  ledger fixture within ``max_kickoff_gap_hours`` (a reschedule makes it
  ambiguous, so it is skipped and reported).
* ``closing`` is used only for prices observed within ``closing_window_minutes``
  before kickoff. GitHub's scheduler has been observed to run 8-19 h late,
  so closing capture is best-effort, and a missing closing price is reported,
  never imputed.
* The raw odds go only into the private store, which is encrypted at rest in CI.
  Only aggregates are published.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

import pandas as pd

from stages.stage1.data_store import canonical_team

API = "https://api.the-odds-api.com/v4/sports/soccer_epl/odds"
SOURCE = "the-odds-api.com v4"
# Preference order: a sharp book first (lowest margin), then large UK books.
BOOKMAKER_PREFERENCE = ("pinnacle", "betfair_ex_uk", "bet365", "williamhill", "unibet_uk", "paddypower",
                        "skybet", "betvictor", "marathonbet", "onexbet")


class OddsCaptureError(RuntimeError):
    pass


@dataclass(frozen=True)
class Price:
    home: str
    away: str
    commence_utc: pd.Timestamp
    bookmaker: str
    observed_at: pd.Timestamp
    odds: tuple


def fetch(api_key: Optional[str] = None, *, regions: str = "uk,eu", timeout: int = 30) -> Dict[str, Any]:
    key = api_key or os.environ.get("ODDS_API_KEY")
    if not key:
        raise OddsCaptureError("ODDS_API_KEY is not set (owner action: add it as a GitHub Actions secret)")
    q = urllib.parse.urlencode({"apiKey": key, "regions": regions, "markets": "h2h",
                                "oddsFormat": "decimal", "dateFormat": "iso"})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "ALEA-paper-trial/1.0"})
    fetched = pd.Timestamp.now(tz="UTC")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - fixed https host
            body = json.loads(r.read().decode("utf-8"))
            remaining = r.headers.get("x-requests-remaining")
    except Exception as exc:  # never echo the URL (it contains the key)
        raise OddsCaptureError(f"odds request failed: {type(exc).__name__}") from None
    return {"fetched_at": fetched.isoformat(), "requests_remaining": remaining, "events": body}


def parse(response: Dict[str, Any], *, preference: Sequence[str] = BOOKMAKER_PREFERENCE) -> List[Price]:
    """One Price per event: the most preferred bookmaker with a complete, timestamped h2h market."""
    fetched = pd.Timestamp(response["fetched_at"])
    if fetched.tzinfo is None:
        raise OddsCaptureError("fetched_at needs a timezone")
    out: List[Price] = []
    for ev in response.get("events", []):
        home, away = ev.get("home_team"), ev.get("away_team")
        if not home or not away or not ev.get("commence_time"):
            continue
        books = {b.get("key"): b for b in ev.get("bookmakers", [])}
        for key in list(preference) + sorted(set(books) - set(preference)):
            b = books.get(key)
            if b is None:
                continue
            m = next((m for m in b.get("markets", []) if m.get("key") == "h2h"), None)
            ts = (m or {}).get("last_update") or b.get("last_update")
            if m is None or not ts:
                continue
            prices = {o.get("name"): o.get("price") for o in m.get("outcomes", [])}
            trio = (prices.get(home), prices.get("Draw"), prices.get(away))
            if any(p is None or float(p) <= 1.0 for p in trio):
                continue
            obs = pd.Timestamp(ts)
            obs = obs.tz_localize("UTC") if obs.tzinfo is None else obs.tz_convert("UTC")
            if obs > fetched:
                continue  # a price "observed" after we fetched it is not trustworthy
            out.append(Price(canonical_team(home), canonical_team(away),
                             pd.Timestamp(ev["commence_time"]).tz_convert("UTC"), key, obs,
                             tuple(float(p) for p in trio)))
            break
    return out


def match_to_forecasts(prices: Iterable[Price], forecasts: Iterable[Dict[str, Any]], *,
                       max_kickoff_gap_hours: float = 6.0) -> Dict[str, Any]:
    """Map prices to ledger fixture keys by (home, away) and kickoff agreement."""
    by_pair = {}
    for f in forecasts:
        by_pair.setdefault((canonical_team(f["home"]), canonical_team(f["away"])), []).append(f)
    matched, skipped = {}, []
    for p in prices:
        cands = by_pair.get((p.home, p.away), [])
        best = None
        for f in cands:
            gap = abs((pd.Timestamp(f["kickoff_at"]).tz_convert("UTC") - p.commence_utc).total_seconds()) / 3600
            if gap <= max_kickoff_gap_hours and (best is None or gap < best[1]):
                best = (f, gap)
        if best is None:
            skipped.append({"home": p.home, "away": p.away, "commence_utc": p.commence_utc.isoformat(),
                            "reason": "no ledger forecast with an agreeing kickoff" if cands else "no ledger forecast"})
        else:
            matched[best[0]["fixture_key"]] = p
    return {"matched": matched, "skipped": skipped}
