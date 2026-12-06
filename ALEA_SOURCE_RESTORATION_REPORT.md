# ALEA source restoration report (Stage 15, 6 Dec 2026)

Scope: the development candidate `dev/alea_predictor_dev.py` (`alea-dc-dev`). The frozen champion `alea_predictor_v2_4_1.py` was not touched (SHA-256 `4cfc61085ae742a550944a410ec81a1b21a47cc8ab7688bde0d879c7c24f022a`, verified with `sha256sum -c SHA256SUMS.txt` before and after).

## 1. What was on GitHub

`main` at `27dd9e2` contained a **34-byte placeholder** instead of the development candidate:

```
TEMPORARY_PLACEHOLDER_WILL_REPLACE
See local file - full content to be provided in next step if needed
```

SHA-256 `9c757f25ddc0d2eaa032523a1d7c2c2603015d9cdce7078f3a21c492a12467e2`. Importing it raises `NameError`, so `dev/tests/test_dev_repairs.py` could not even be collected, and `scripts/run_stage9_mle_backtest.py --model dev` was broken on `main`.

History of the file on `main` (5 Dec 2026, Stage 14):

| Commit | Bytes | SHA-256 (prefix) | Content |
|---|---:|---|---|
| `8fbba97` (13 Nov, original publication) | 96 130 | `4d15751b74c0` | full development candidate, with `warnings.filterwarnings("ignore")` |
| `ffa66a7` (added regression test) | 96 130 | `4d15751b74c0` | unchanged from `8fbba97` |
| `c792ba7` | 11 | `83acce8cff05` | placeholder |
| `400b0b2` | 67 | `92d952b28920` | placeholder |
| `8bf5016` | 605 | `17982d80ba2e` | docstring stub stating that "the full text is not inlined here" |
| `031751d` → `27dd9e2` (HEAD) | 34 | `9c757f25ddc0` | placeholder |

All 12 other remote branches and the private `gopolang-453/connectimus` copy (`connectimus/alea/dev/alea_predictor_dev.py`) carry the same 96 130-byte file, SHA-256 `4d15751b…890a0`. No branch, PR ref or the private repository contains a 96 372-byte file or any file with SHA-256 `9272923a4379cbb96e590dc6024c84177f449a7e185a844a890ad0691d8449f3`.

## 2. The reported 96 372-byte repair

The Stage 14 document says a locally verified file of 96 372 bytes with SHA-256 `9272923a…8449f3` existed but was never pushed. **That file is not recoverable**: it is not in any git object of either repository (`git rev-list --all --objects` was searched; no blob of that size or hash), and the local workspace that produced it no longer exists. The 242-byte difference from the 96 130-byte original is consistent with replacing the one-line filter with a short comment, which is what the commit messages describe, but the exact bytes cannot be reconstructed, so the hash `9272923a…` **cannot be reproduced and is not claimed**.

## 3. What was restored

Reconstruction from verifiable sources only:

1. Start from the last complete development file in git, `ffa66a7:dev/alea_predictor_dev.py` (byte-identical to the original `8fbba97` publication; SHA-256 `4d15751b…890a0`).
2. Apply exactly one change, the one every Stage 14 commit message describes: delete the module-level `warnings.filterwarnings("ignore")` (line 127) and replace it with a three-line comment.

```
diff ffa66a7:dev/alea_predictor_dev.py dev/alea_predictor_dev.py
126,127c126,128
< import warnings
< warnings.filterwarnings("ignore")
---
> import warnings  # Stage 14 / ALEA-A05: no process-wide warning filter is installed here.
> # The frozen v2.4.1 champion installs a blanket "ignore" filter at import time; this development
> # candidate does not, so numerical, optimiser and data-conversion warnings stay visible.
```

Restored file: **96 356 bytes, SHA-256 `70dbebb364b42d4c33aa79adba147b6d7c2e75d20834bbff226526fa32f01d0b`**. This is the new authoritative development-candidate fingerprint; it supersedes the unverifiable `9272923a…` value.

The remaining difference between the development candidate and the champion is unchanged from November (verified by `diff`): `MODEL_VERSION="alea-dc-dev"`, two extra `Manchester United` aliases, the `reg=0` unboundedness guard in `fit_model`, a 3-log-point strength sanity check, and `reg=0` removed from the default `tune_params` grid.

## 4. Test changes

* **The existing runtime half of `test_warnings_are_not_globally_suppressed` could never fail.** It called `warnings.simplefilter("always")` itself inside `catch_warnings`, which overrides any blanket filter. It now resets the filters, re-imports the dev module and inspects `warnings.filters` for a blanket `ignore` entry.
* Negative controls: the test **fails** on the original `4d15751b` file, and **fails** on a variant using `warnings.simplefilter("ignore")` (which the source-text check alone would not catch). It passes on the restored file.
* Added `test_champion_still_has_blanket_filter_documented`, which records that the frozen champion still has the filter (ALEA-A05 is resolved in dev only, by design).
* **`dev/tests` was never run by pytest or CI**: `pytest.ini` had `testpaths = tests stages`. It is now `tests stages dev/tests`, so the Stage 14 regression test runs on every push.

## 5. Verification

```
sha256sum -c SHA256SUMS.txt                     # champion, v2.3.1, value engine: OK
python -m pytest -q dev/tests                  # 7 passed
python -m pytest -q                            # full suite, see ALEA_FINAL_TECHNICAL_REPORT.md §Test evidence
```

Remote verification after push is recorded in the pull-request description and in `ALEA_FINAL_TECHNICAL_REPORT.md`.
