"""Independent audit of the prospective ledger's git history (ALEA-R07).

The ledger's SQLite triggers stop UPDATE/DELETE through the normal API, but a
SQLite file can always be rewritten. Tamper-evidence therefore comes from
git: each data commit on the ledger branch is an externally timestamped
snapshot. This script checks, for every commit that touched ``ledger.sqlite``:

1. append-only: every row in every table of the previous snapshot is present,
   byte-identical, in the next snapshot;
2. pre-kickoff: every prediction has ``predicted_at < kickoff_at``;
3. externally dated: every prediction first appears in a commit whose
   committer timestamp is >= its ``predicted_at`` and < its ``kickoff_at``
   (so it cannot have been back-dated after kickoff);
4. settlement consistency: every outcome row matches the latest result
   observation for that fixture unless an auditable correction exists.

Usage: python scripts/audit_ledger_history.py [--ref origin/prospective-ledger] [--json out.json]
Exit code 0 = all checks pass, 1 = a check failed.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

TABLES = ("predictions", "challenger_predictions", "outcomes", "result_observations",
          "outcome_corrections", "fixture_events", "data_quality_issues", "runs")


def _git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _rows(db: Path, table: str) -> set:
    con = sqlite3.connect(db)
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            return set()
        return set(tuple(r) for r in con.execute(f"SELECT * FROM {table}"))
    finally:
        con.close()


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def audit(repo: Path, ref: str, path: str = "ledger.sqlite") -> dict:
    log = _git("log", "--reverse", "--format=%H %cI", ref, "--", path, cwd=repo).split("\n")
    commits = [l.split() for l in log if l.strip()]
    report = {"ref": ref, "commits": [], "failures": []}
    prev = None
    first_seen: dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        for sha, when in commits:
            db = Path(tmp) / f"{sha}.sqlite"
            db.write_bytes(subprocess.run(["git", "show", f"{sha}:{path}"], cwd=repo, check=True,
                                          capture_output=True).stdout)
            snap = {t: _rows(db, t) for t in TABLES}
            entry = {"commit": sha[:10], "committed_at": when, **{f"n_{t}": len(v) for t, v in snap.items()}}
            if prev is not None:
                for t in TABLES:
                    missing = prev[t] - snap[t]
                    if missing:
                        report["failures"].append(f"{sha[:10]}: {len(missing)} row(s) of {t} removed or altered")
            con = sqlite3.connect(db)
            for key, pa, ko in con.execute("SELECT fixture_key, predicted_at, kickoff_at FROM predictions"):
                if _ts(pa) >= _ts(ko):
                    report["failures"].append(f"{key}: predicted_at {pa} is not before kickoff {ko}")
                if key not in first_seen:
                    first_seen[key] = (sha[:10], when, pa, ko)
            con.close()
            report["commits"].append(entry)
            prev = snap
        # external dating
        lead = []
        for key, (sha, when, pa, ko) in first_seen.items():
            c = _ts(when)
            if c < _ts(pa):
                report["failures"].append(f"{key}: first committed {when} before its own predicted_at {pa}")
            if c >= _ts(ko):
                report["failures"].append(f"{key}: first committed {when}, at/after kickoff {ko} (possible back-dating)")
            lead.append((_ts(ko) - c).total_seconds() / 3600)
        report["n_predictions"] = len(first_seen)
        report["min_hours_commit_to_kickoff"] = min(lead) if lead else None
        # settlement consistency on the final snapshot
        if commits:
            con = sqlite3.connect(Path(tmp) / f"{commits[-1][0]}.sqlite")
            for key, hg, ag in con.execute("SELECT fixture_key, home_goals, away_goals FROM outcomes"):
                obs = con.execute("SELECT home_goals, away_goals FROM result_observations WHERE fixture_key=? "
                                  "ORDER BY observation_id DESC LIMIT 1", (key,)).fetchone()
                cor = con.execute("SELECT home_goals, away_goals FROM outcome_corrections WHERE fixture_key=? "
                                  "ORDER BY correction_id DESC LIMIT 1", (key,)).fetchone()
                if obs is None and cor is None:
                    report["failures"].append(f"{key}: outcome without any observation or correction")
                elif cor is None and tuple(obs) != (hg, ag):
                    report["failures"].append(f"{key}: outcome {hg}-{ag} differs from latest observation {tuple(obs)}")
            con.close()
    report["passed"] = not report["failures"]
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--ref", default="origin/prospective-ledger")
    ap.add_argument("--path", default="ledger.sqlite")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    rep = audit(Path(a.repo), a.ref, a.path)
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "commits"}, indent=1))
    for c in rep["commits"]:
        print(c)
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
