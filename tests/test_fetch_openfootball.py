"""Regression tests for strict OpenFootball historical-data parsing."""

import json

from scripts.fetch_openfootball import parse_openfootball_file


def test_bare_score_arrays_are_excluded_and_audited(tmp_path):
    source = {
        "matches": [
            {
                "date": "2025-08-16",
                "team1": "Aston Villa FC",
                "team2": "Newcastle United FC",
                "score": [0, 0],
            },
            {
                "date": "2025-08-15",
                "team1": "Liverpool FC",
                "team2": "AFC Bournemouth",
                "score": {"ft": [4, 2]},
            },
        ]
    }
    path = tmp_path / "season.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    ambiguous = []

    frame = parse_openfootball_file(
        path, "2025-26", ambiguous_scores=ambiguous
    )

    assert len(frame) == 1
    assert frame.iloc[0]["FTHG"] == 4
    assert frame.iloc[0]["FTAG"] == 2
    assert len(ambiguous) == 1
    assert ambiguous[0]["home"] == "Aston Villa FC"
    assert ambiguous[0]["raw_score"] == [0, 0]


def test_2019_20_observed_wrong_year_is_corrected_and_recorded(tmp_path):
    source = {
        "matches": [
            {
                "date": "2019-06-20",
                "team1": "Team A",
                "team2": "Team B",
                "score": {"ft": [1, 0]},
            }
        ]
    }
    path = tmp_path / "season.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    corrections = []

    frame = parse_openfootball_file(
        path, "2019-20", corrections=corrections
    )

    assert str(frame.iloc[0]["Date"]) == "2020-06-20"
    assert corrections == [
        {"index": 0, "listed": "2019-06-20", "corrected": "2020-06-20"}
    ]

 
def test_verified_score_override_is_applied_and_audited(tmp_path):
    source = {
        "matches": [{
            "date": "2025-08-16", "team1": "Aston Villa FC",
            "team2": "Newcastle United FC", "score": [0, 0],
        }]
    }
    path = tmp_path / "season.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    overrides = {"0": {
        "date": "2025-08-16", "home": "Aston Villa FC",
        "away": "Newcastle United FC", "raw_score": [0, 0],
        "verified_ft": [0, 0], "status": "VERIFIED",
        "source_urls": ["https://example.test/match"],
    }}
    ambiguous, reconciled = [], []
    frame = parse_openfootball_file(
        path, "2025-26", score_overrides=overrides,
        ambiguous_scores=ambiguous, reconciled_scores=reconciled,
    )
    assert len(frame) == 1
    assert frame.iloc[0]["FTHG"] == 0 and frame.iloc[0]["FTAG"] == 0
    assert ambiguous == []
    assert reconciled[0]["verified_ft"] == [0, 0]


def test_verified_score_override_fails_closed_on_fixture_mismatch(tmp_path):
    source = {
        "matches": [{
            "date": "2025-08-16", "team1": "Aston Villa FC",
            "team2": "Newcastle United FC", "score": [0, 0],
        }]
    }
    path = tmp_path / "season.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    overrides = {"0": {
        "date": "2025-08-16", "home": "Aston Villa FC",
        "away": "Different Team", "raw_score": [0, 0],
        "verified_ft": [0, 0], "status": "VERIFIED",
    }}
    import pytest
    with pytest.raises(ValueError, match="identity mismatch"):
        parse_openfootball_file(path, "2025-26", score_overrides=overrides)
