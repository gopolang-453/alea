"""Paper-betting trial (Stage 16, section 9).

Paper only. Nothing here places a bet or talks to a bookmaker. The store is a
private SQLite file (``data/private/paper_trial.sqlite``, git-ignored) because
the odds it holds come from personal-use sources.

Integrity rules enforced in code:

* the rule (``config/paper_trial_rule.json``) is hashed and the hash is stored
  with every decision, so a rule change is visible and cannot be retro-applied;
* every table is append-only (SQLite triggers reject UPDATE and DELETE);
* a decision must be made after the forecast was recorded and before kickoff,
  using an odds snapshot observed at or before the decision time;
* one decision per fixture per rule (a later decision cannot replace it);
* "no bet" decisions are stored too, so selection is auditable;
* stakes are flat; there is no mechanism to vary them.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

import numpy as np
import pandas as pd

from stages.stage16 import metrics as M

OUTCOMES = ("H", "D", "A")
DEFAULT_RULE = Path(__file__).resolve().parents[2] / "config" / "paper_trial_rule.json"


class PaperTrialError(ValueError):
    """A decision or record that would break the trial's integrity rules."""


# --------------------------------------------------------------------- rule --
def load_rule(path: Path = DEFAULT_RULE) -> Dict[str, Any]:
    raw = Path(path).read_bytes()
    rule = json.loads(raw)
    rule["_sha256"] = hashlib.sha256(raw).hexdigest()
    return rule


def select_bet(p: Sequence[float], odds: Sequence[float], min_edge: float) -> Dict[str, Any]:
    """Highest-EV outcome; a bet only if EV >= min_edge. EV = p * odds - 1."""
    p = np.asarray(p, float)
    o = np.asarray(odds, float)
    if p.shape != (3,) or o.shape != (3,) or np.any(~np.isfinite(o)) or np.any(o <= 1.0):
        raise PaperTrialError("need three probabilities and three decimal odds > 1")
    ev = p * o - 1.0
    k = int(np.argmax(ev))
    out = {"ev": [float(x) for x in ev], "best": OUTCOMES[k], "best_ev": float(ev[k]),
           "implied": [float(x) for x in 1.0 / o]}
    if ev[k] >= min_edge:
        out.update(selection=OUTCOMES[k], odds=float(o[k]), reason=f"EV {ev[k]:+.3f} >= {min_edge:.3f}")
    else:
        out.update(selection=None, odds=None, reason=f"best EV {ev[k]:+.3f} < {min_edge:.3f}")
    return out


def profit(selection: Optional[str], odds: Optional[float], outcome: str, stake: float = 1.0) -> float:
    if selection is None:
        return 0.0
    return stake * (odds - 1.0) if selection == outcome else -stake


# ------------------------------------------------------------------ metrics --
def max_drawdown(profits: Sequence[float]) -> float:
    """Largest peak-to-trough fall of cumulative profit (units, >= 0)."""
    c = np.concatenate([[0.0], np.cumsum(np.asarray(profits, float))])
    return float(np.max(np.maximum.accumulate(c) - c))


def bet_metrics(bets: pd.DataFrame) -> Dict[str, Any]:
    """``bets``: one row per placed paper bet with columns date, selection, odds,
    profit and optionally closing_odds and closing_fair_p (de-vigged closing
    probability of the selection). Stake is 1 unit per bet."""
    n = int(len(bets))
    if n == 0:
        return {"n_bets": 0}
    bets = bets.sort_values("date", kind="stable").reset_index(drop=True)
    pr = bets["profit"].to_numpy(float)
    blocks = M.week_blocks(bets["date"])
    ci = M.mean_ci(pr, blocks)
    out: Dict[str, Any] = {
        "n_bets": n, "staked": float(n), "profit": float(pr.sum()),
        "roi": float(pr.mean()), "roi_ci95": ci["ci95"], "ci_method": ci["ci_method"],
        "yield": float(pr.sum() / n),
        "hit_rate": float((pr > 0).mean()), "mean_odds": float(bets["odds"].mean()),
        "max_drawdown_units": max_drawdown(pr),
        "n_week_blocks": len(blocks),
    }
    if "closing_odds" in bets and bets["closing_odds"].notna().any():
        b = bets[bets["closing_odds"].notna()]
        clv_raw = (b["odds"] / b["closing_odds"] - 1.0).to_numpy(float)
        out["clv_raw_mean"] = float(clv_raw.mean())
        out["clv_raw_ci95"] = M.mean_ci(clv_raw, M.week_blocks(b["date"]))["ci95"]
        out["beat_closing_share"] = float((clv_raw > 0).mean())
        if "closing_fair_p" in b and b["closing_fair_p"].notna().any():
            dv = (b["odds"] * b["closing_fair_p"] - 1.0).to_numpy(float)
            out["clv_devig_ev_mean"] = float(dv.mean())
            out["clv_devig_ev_ci95"] = M.mean_ci(dv, M.week_blocks(b["date"]))["ci95"]
        out["n_with_closing"] = int(len(b))
    out["by_selection"] = {
        s: {"n": int((bets.selection == s).sum()),
            "roi": float(bets.loc[bets.selection == s, "profit"].mean()) if (bets.selection == s).any() else None}
        for s in OUTCOMES}
    return out


# -------------------------------------------------------------------- store --
_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS odds_snapshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fixture_key TEXT NOT NULL, observed_at TEXT NOT NULL, kind TEXT NOT NULL,
  source TEXT NOT NULL, bookmaker TEXT NOT NULL,
  odds_home REAL NOT NULL, odds_draw REAL NOT NULL, odds_away REAL NOT NULL,
  recorded_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  fixture_key TEXT NOT NULL, rule_id TEXT NOT NULL, rule_sha256 TEXT NOT NULL,
  decided_at TEXT NOT NULL, kickoff_utc TEXT NOT NULL, predicted_at TEXT NOT NULL,
  p_home REAL NOT NULL, p_draw REAL NOT NULL, p_away REAL NOT NULL,
  odds_snapshot_id INTEGER NOT NULL REFERENCES odds_snapshots(id),
  selection TEXT, odds REAL, ev REAL NOT NULL, min_edge REAL NOT NULL, reason TEXT NOT NULL,
  UNIQUE (fixture_key, rule_id));
CREATE TABLE IF NOT EXISTS settlements (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  decision_id INTEGER NOT NULL UNIQUE REFERENCES decisions(id),
  settled_at TEXT NOT NULL, outcome TEXT NOT NULL, profit REAL NOT NULL,
  closing_snapshot_id INTEGER REFERENCES odds_snapshots(id));
"""
_TABLES = ("odds_snapshots", "decisions", "settlements")


def _ts(x: Any) -> pd.Timestamp:
    t = pd.Timestamp(x)
    if t.tzinfo is None:
        raise PaperTrialError(f"timestamp without timezone: {x!r}")
    return t.tz_convert("UTC")


@dataclass
class PaperTrialStore:
    path: Path

    def __post_init__(self) -> None:
        self.path = Path(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(self.path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(_SCHEMA)
        for t in _TABLES:
            for op in ("UPDATE", "DELETE"):
                self.con.execute(
                    f"CREATE TRIGGER IF NOT EXISTS {t}_no_{op.lower()} BEFORE {op} ON {t} "
                    f"BEGIN SELECT RAISE(ABORT, '{t} is append-only'); END")
        self.con.execute("INSERT OR IGNORE INTO meta VALUES ('purpose', 'paper trading only; no real money')")
        self.con.commit()

    def close(self) -> None:
        self.con.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    # ---- writes ----
    def add_odds(self, fixture_key: str, observed_at: str, kind: str, odds: Sequence[float], *,
                 source: str, bookmaker: str, now: Optional[str] = None) -> int:
        if kind not in ("pre_decision", "closing"):
            raise PaperTrialError("kind must be pre_decision or closing")
        obs = _ts(observed_at)
        rec = _ts(now) if now else pd.Timestamp.now(tz="UTC")
        if obs > rec:
            raise PaperTrialError("odds cannot be observed in the future")
        if len(odds) != 3 or any(float(o) <= 1.0 for o in odds):
            raise PaperTrialError("need three decimal odds > 1")
        cur = self.con.execute(
            "INSERT INTO odds_snapshots (fixture_key, observed_at, kind, source, bookmaker, odds_home, odds_draw,"
            " odds_away, recorded_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (fixture_key, obs.isoformat(), kind, source, bookmaker, *map(float, odds), rec.isoformat()))
        self.con.commit()
        return int(cur.lastrowid)

    def decide(self, *, fixture_key: str, prediction: Dict[str, Any], kickoff_utc: str, decided_at: str,
               odds_snapshot_id: int, rule: Dict[str, Any]) -> Dict[str, Any]:
        dec, ko, pred_at = _ts(decided_at), _ts(kickoff_utc), _ts(prediction["predicted_at"])
        if not pred_at <= dec:
            raise PaperTrialError("decision precedes the forecast it uses")
        if not dec < ko:
            raise PaperTrialError("decision is not before kickoff")
        snap = self.con.execute("SELECT * FROM odds_snapshots WHERE id=?", (odds_snapshot_id,)).fetchone()
        if snap is None or snap["fixture_key"] != fixture_key or snap["kind"] != "pre_decision":
            raise PaperTrialError("odds snapshot missing, for another fixture, or not a pre-decision price")
        if _ts(snap["observed_at"]) > dec:
            raise PaperTrialError("odds were observed after the decision time")
        p = [prediction["p_home"], prediction["p_draw"], prediction["p_away"]]
        s = select_bet(p, [snap["odds_home"], snap["odds_draw"], snap["odds_away"]], float(rule["min_edge"]))
        try:
            self.con.execute(
                "INSERT INTO decisions (fixture_key, rule_id, rule_sha256, decided_at, kickoff_utc, predicted_at,"
                " p_home, p_draw, p_away, odds_snapshot_id, selection, odds, ev, min_edge, reason)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (fixture_key, rule["rule_id"], rule["_sha256"], dec.isoformat(), ko.isoformat(), pred_at.isoformat(),
                 *map(float, p), odds_snapshot_id, s["selection"], s["odds"], s["best_ev"], float(rule["min_edge"]),
                 s["reason"]))
        except sqlite3.IntegrityError as exc:
            raise PaperTrialError(f"a decision already exists for {fixture_key} under {rule['rule_id']}") from exc
        self.con.commit()
        return s

    def settle(self, decision_id: int, outcome: str, settled_at: str,
               closing_snapshot_id: Optional[int] = None) -> float:
        if outcome not in OUTCOMES:
            raise PaperTrialError("outcome must be H, D or A")
        d = self.con.execute("SELECT * FROM decisions WHERE id=?", (decision_id,)).fetchone()
        if d is None:
            raise PaperTrialError("unknown decision")
        if _ts(settled_at) <= _ts(d["kickoff_utc"]):
            raise PaperTrialError("cannot settle before kickoff")
        pr = profit(d["selection"], d["odds"], outcome)
        try:
            self.con.execute("INSERT INTO settlements (decision_id, settled_at, outcome, profit, closing_snapshot_id)"
                             " VALUES (?,?,?,?,?)", (decision_id, _ts(settled_at).isoformat(), outcome, pr,
                                                     closing_snapshot_id))
        except sqlite3.IntegrityError as exc:
            raise PaperTrialError("decision already settled") from exc
        self.con.commit()
        return pr

    # ---- reads ----
    def decisions(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self.con.execute("SELECT * FROM decisions ORDER BY id")]

    def report(self) -> Dict[str, Any]:
        rows = [dict(r) for r in self.con.execute(
            "SELECT d.*, s.outcome, s.profit, c.odds_home AS c_h, c.odds_draw AS c_d, c.odds_away AS c_a"
            " FROM decisions d LEFT JOIN settlements s ON s.decision_id = d.id"
            " LEFT JOIN odds_snapshots c ON c.id = s.closing_snapshot_id ORDER BY d.id")]
        placed = [r for r in rows if r["selection"] and r["outcome"]]
        bets = pd.DataFrame([{
            "date": r["kickoff_utc"][:10], "selection": r["selection"], "odds": r["odds"], "profit": r["profit"],
            **closing_columns(r["selection"], (r["c_h"], r["c_d"], r["c_a"]))} for r in placed])
        return {"decisions": len(rows), "no_bet": sum(1 for r in rows if not r["selection"]),
                "bets_unsettled": sum(1 for r in rows if r["selection"] and not r["outcome"]),
                "rule_hashes": sorted({r["rule_sha256"] for r in rows}),
                "metrics": bet_metrics(bets) if len(bets) else {"n_bets": 0}}


def closing_columns(selection: str, closing: Iterable[Optional[float]]) -> Dict[str, Optional[float]]:
    c = list(closing)
    if any(x is None or not np.isfinite(x) or x <= 1 for x in c):
        return {"closing_odds": None, "closing_fair_p": None}
    inv = 1.0 / np.asarray(c, float)
    k = OUTCOMES.index(selection)
    return {"closing_odds": float(c[k]), "closing_fair_p": float(inv[k] / inv.sum())}
