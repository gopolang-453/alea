"""Tests for scripts/audit_ledger_history.py (ALEA-R07), with negative controls."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_ledger_history as audit  # noqa: E402


def _db(path: Path, rows):
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE predictions (fixture_key TEXT PRIMARY KEY, predicted_at TEXT, kickoff_at TEXT, p_home REAL)")
    con.execute("CREATE TABLE outcomes (fixture_key TEXT PRIMARY KEY, home_goals INT, away_goals INT)")
    con.execute("CREATE TABLE result_observations (observation_id INTEGER PRIMARY KEY, fixture_key TEXT, home_goals INT, away_goals INT)")
    con.execute("CREATE TABLE outcome_corrections (correction_id INTEGER PRIMARY KEY, fixture_key TEXT, home_goals INT, away_goals INT)")
    con.executemany("INSERT INTO predictions VALUES (?,?,?,?)", rows)
    con.commit(); con.close()


def _commit(repo: Path, when: str, msg: str):
    env = {**os.environ, "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
    subprocess.run(["git", "add", "ledger.sqlite"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg], cwd=repo, check=True, env=env)


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    return tmp_path


A = ("2026-11-28|a|b", "2026-11-24T14:00:00+00:00", "2026-11-28T15:00:00+00:00", 0.4)
B = ("2026-12-05|c|d", "2026-12-01T10:00:00+00:00", "2026-12-05T15:00:00+00:00", 0.5)


def test_clean_history_passes(repo):
    _db(repo / "ledger.sqlite", [A]); _commit(repo, "2026-11-24T15:00:00+00:00", "1")
    _db(repo / "ledger.sqlite", [A, B]); _commit(repo, "2026-12-01T11:00:00+00:00", "2")
    rep = audit.audit(repo, "main")
    assert rep["passed"], rep["failures"]
    assert rep["n_predictions"] == 2


def test_altered_row_is_detected(repo):
    _db(repo / "ledger.sqlite", [A]); _commit(repo, "2026-11-24T15:00:00+00:00", "1")
    _db(repo / "ledger.sqlite", [A[:3] + (0.9,)]); _commit(repo, "2026-11-25T15:00:00+00:00", "2")
    rep = audit.audit(repo, "main")
    assert not rep["passed"]
    assert any("removed or altered" in f for f in rep["failures"])


def test_backdated_row_first_committed_after_kickoff_is_detected(repo):
    _db(repo / "ledger.sqlite", [A]); _commit(repo, "2026-11-24T15:00:00+00:00", "1")
    _db(repo / "ledger.sqlite", [A, B]); _commit(repo, "2026-12-06T09:00:00+00:00", "2")  # after B's kickoff
    rep = audit.audit(repo, "main")
    assert not rep["passed"]
    assert any("possible back-dating" in f for f in rep["failures"])


def test_outcome_disagreeing_with_observation_is_detected(repo):
    _db(repo / "ledger.sqlite", [A])
    con = sqlite3.connect(repo / "ledger.sqlite")
    con.execute("INSERT INTO result_observations VALUES (1, ?, 2, 1)", (A[0],))
    con.execute("INSERT INTO outcomes VALUES (?, 1, 1)", (A[0],))
    con.commit(); con.close()
    _commit(repo, "2026-11-24T15:00:00+00:00", "1")
    rep = audit.audit(repo, "main")
    assert any("differs from latest observation" in f for f in rep["failures"])
