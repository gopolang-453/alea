# Research Data Adapter (read-only)

## Purpose

Provide historical match records and pre-match features for walk-forward evaluation of Candidates A and B **without** touching the production ledger or the champion’s live data paths.

## Required interface

Any concrete adapter must implement:

```python
class ResearchDataAdapter:
    def fixtures(self, season_start: str, season_end: str) -> pd.DataFrame:
        """
        Return a DataFrame with at least:
            Date, HomeTeam, AwayTeam, FTHG, FTAG
        Optionally:
            lambda_h_champion, lambda_a_champion   # pre-match rates used by the frozen champion
        Rows must be ordered by Date ascending.
        """

    def chronological_folds(self, min_train_matches: int = 380):
        """
        Yield (train_df, test_df) pairs that respect the same calendar-date
        cut-offs used in the champion’s Stage 9 / Stage 15 audits.
        No match may appear in both train and test of the same fold.
        """
```

## Source of truth

The historical records must be identical (or a verified superset) of those used by the frozen champion’s previous audits. Fixture identity is defined by (Date, HomeTeam, AwayTeam) after the same team-name normalisation the champion applies.

## Explicit prohibitions

- Do not open or write to `ledger.sqlite` or any prospective-ledger artefact.
- Do not call the production prediction service.
- Do not use the 30 settled prospective fixtures for parameter estimation or model selection.

## Current status

The validated SQLite store is now reproducibly rebuilt from the committed OpenFootball archive and verified score sidecar. A concrete read-only adapter is implemented in `experiments/run_track1.py` as `SQLiteResearchDataAdapter`. It generates the frozen champion's pre-match expected-goal rates on strict chronological folds; it does not depend on a pre-existing lambda cache. Candidate dependence parameters are fitted only from earlier out-of-fold predictions. The Track 1 runner writes a JSON report and prediction CSV and never reads or writes the prospective ledger.

Run it with:

```bash
PYTHONPATH=research/draw-mathematical-alternatives \\
python research/draw-mathematical-alternatives/experiments/run_track1.py \\
  --database /path/to/alea_openfootball.sqlite \\
  --output /path/to/track1_report.json
```

The full run is now part of the research GitHub Actions workflow. Track 2 (independent team-strength estimation) remains separate and is not yet implemented.
