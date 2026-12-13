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

A concrete adapter that loads OpenFootball / football-data files is **not yet connected** in this environment because the raw historical files and the champion’s cached λ estimates are not present. The interface and the evaluation harness are ready; connecting the adapter is the remaining data-engineering step that must be performed in an environment that has the files.
