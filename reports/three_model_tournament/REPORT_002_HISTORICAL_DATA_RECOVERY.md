# REPORT_002 — Historical Data Recovery (Stage 9 dataset)

**Investigation date:** 15 December 2026  
**Branch:** `research/three-model-math`  
**Investigated commit:** `6e247912c94e63f07508b6c37830c95cefc10e7e` (HEAD of branch at investigation time)  
**Objective:** Recover the exact binary file `data/alea_openfootball.sqlite` used for the original Stage 9 backtesting, with expected SHA-256 fingerprint:

```
37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b
```

Expected content: 2,660 Premier League matches, seasons 2019–20 through 2025–26.

**Production safeguards observed:**  
- Frozen champion `alea_predictor_v2_4_1.py` was not modified.  
- Official prospective prediction ledger was not touched.  
- No dataset was substituted or claimed to be the original.  
- No fabrication of a successful recovery.

---

## 1. Locations and sources investigated

| Location / source | Method | Outcome |
|---|---|---|
| Recursive tree of `research/three-model-math` | `get_repository_tree` (recursive) | No `data/` directory; no `*.sqlite` files present |
| Recursive tree of `main` | Same | Identical: data/ and sqlite files absent |
| `.gitignore` | Direct read | Explicitly excludes `data/`, `*.sqlite`, `*.sqlite-shm`, `*.sqlite-wal` |
| Code search for filename `alea_openfootball.sqlite` | GitHub code search (all indexed content) | 0 hits |
| Code search for the exact fingerprint `37afdac1…` | GitHub code search | 0 hits in file contents (fingerprint appears only in narrative reports) |
| Code search for “2660”, “Stage 9”, “openfootball” | GitHub code search | Narrative references only; no binary or committed database |
| Commit search for “alea_openfootball.sqlite” | `search_commits` | 1 relevant commit message (prospective work) but no file addition |
| Commits touching path `data` on the branch | `list_commits` with path filter | Empty result set |
| `SHA256SUMS.txt` | Direct read | Contains only Python source hashes; no database entry |
| Stage 9 workflow | `.github/workflows/stage9-historical-backtest.yml` | Fetches data at runtime, uploads manifests as artifacts (retention 30 days); does not commit the sqlite |
| Existing three-model reports (000–004) | Direct read | Explicitly note that the raw sqlite is not in the tracked tree |
| `ALEA_DATA_PIPELINE_AUDIT.md` | Direct read | Documents the construction pipeline and states the fingerprint as the reference for the Stage 9 store |
| `ALEA_EXPERIMENT_REGISTER.md` | Direct read | Treats the fingerprint as the governing dataset for Stage 15 experiments |
| `STAGE9_BACKTEST_REPORT.md` | Direct read | Early report used a different 1,900-match subset; later superseded |
| `scripts/fetch_openfootball.py` | Direct read | The reconstruction entry point (see section 3) |
| GitHub Actions artifacts | Not directly enumerable via available tools; workflow retains artifacts 30 days | Historical runs may still hold manifests; the binary sqlite itself is never uploaded |

**Conclusion of inventory:** The exact binary has never been part of the committed repository content. It is intentionally local-only.

---

## 2. Recovery attempts and outcomes

### Attempt A — Direct presence in any branch / tag / commit
- Searched current branch, main, and commit history for the path and filename.
- **Outcome:** Not found. Git history contains no blob for `data/alea_openfootball.sqlite`.

### Attempt B — Recovery from Git objects / previous commits
- Path-filtered commit lists returned empty.
- Because the file is git-ignored, it was never added; therefore it cannot be restored from history without rewriting history (explicitly forbidden).

### Attempt C — Reconstruction via committed pipeline
- Script `scripts/fetch_openfootball.py` is present and documented.
- It:
  1. Downloads season JSON from `https://raw.githubusercontent.com/openfootball/football.json/master/{season}/en.1.json`.
  2. Applies a narrow, logged 66-date correction for 2019–20 post-restart matches whose year was written as 2019 instead of 2020.
  3. Ingests into `PersistentDataStore` and writes `data/alea_openfootball.sqlite`.
  4. Prints the store fingerprint.
- The 66-date correction logic is committed and deterministic given identical upstream JSON.
- **Outcome:** Reconstruction of a *logically equivalent* dataset is possible, but the **exact binary fingerprint** cannot be guaranteed. Upstream OpenFootball files are mutable; any change to a single byte, ordering, or additional match produces a different SHA-256 of the resulting sqlite.

### Attempt D — Artifact / local workspace search
- No `.sqlite` files exist in the investigation workspace.
- Workflow artifacts (manifests only) were not downloadable in this session.

### Attempt E — Use of committed prediction files as proxy
- `results/stage9_mle/predictions.csv` (2,280 forecasts) is present and contains per-fold `training_data_sha256` values.
- These are hashes of the *training frames*, not of the full store. They confirm that a consistent store was used historically, but do not recover the store itself.

**No candidate binary was obtained that could be fingerprinted.**

---

## 3. Candidate files and fingerprints

| Candidate | Source | SHA-256 | Match count / seasons | Verdict |
|---|---|---|---|---|
| `data/alea_openfootball.sqlite` (expected) | Local / original Stage 9 run | `37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b` | 2,660 / 2019-20…2025-26 | **Not recovered** |
| Any other sqlite in repo | — | — | — | None present |
| Re-fetched store (hypothetical) | `scripts/fetch_openfootball.py` today | Unknown (upstream may differ) | Expected 2,660 if upstream complete | Would be a *reconstructed* dataset, not the exact original |

No candidate passed the fingerprint test because no binary was recovered.

---

## 4. Match counts, season coverage, and known properties (from documentation)

From `ALEA_DATA_PIPELINE_AUDIT.md` and the experiment register (narrative only):

- 2,660 = 7 seasons × 380 matches.
- Seasons: 2019-20 through 2025-26.
- 66 upstream 2019-20 dates corrected by the committed manifest logic.
- All 2,660 rows join one-to-one with football-data.co.uk on date and goals (local check, not re-executed here).
- Zero duplicates, self-matches or missing goals asserted by stage-1 tests.

These properties describe the *intended* store; they do not constitute recovery of the binary.

---

## 5. Fingerprint verification

**Expected fingerprint was not verified against any recovered file.**  
No file existed to hash.

---

## 6. Remaining blockers

1. **Exact binary recovery is impossible from the public repository.** The file was never committed.
2. **Upstream mutability.** Re-running `fetch_openfootball.py` may produce a different fingerprint even if the logical match set is identical.
3. **Missing original raw manifests / JSON snapshots.** The workflow uploads `data/raw/openfootball/*.manifest.json` as artifacts, but those are short-lived and were not available for this investigation.
4. **No local copy** of the original sqlite was present in the investigation environment.
5. Fold definitions and the full prediction set (`results/stage9_mle/predictions.csv`) *are* available and can still be used for model comparison, but they presuppose the same training data.

---

## 7. Exact next step for the three-model tournament

**Do not begin the historical three-model tournament claiming the original Stage 9 dataset until one of the following is true:**

**Option A (preferred for exact reproducibility)**  
Owner supplies the original `data/alea_openfootball.sqlite` (or a verified backup) whose SHA-256 matches `37afdac1…`. Place it under the git-ignored `data/` path and re-verify the fingerprint and row count before any comparison.

**Option B (new labelled baseline)**  
1. Re-run `python scripts/fetch_openfootball.py --seasons 2019-20 2020-21 2021-22 2022-23 2023-24 2024-25 2025-26`.  
2. Record the new store fingerprint, row count, season coverage, and the full set of date-correction manifests.  
3. Explicitly label the resulting store as a *reconstructed 2026-12 baseline*, not the original Stage 9 store.  
4. Re-run the champion walk-forward on the new store and confirm bit-level agreement (or document any divergence) with the committed `results/stage9_mle/predictions.csv`.  
5. Only then proceed with Models B and C under the new labelled baseline, keeping the original Stage 9 numbers as historical reference only.

**Option C**  
If the owner has the original raw OpenFootball JSON files + the exact 66-date correction list from the original run, those can be used to rebuild a store whose fingerprint can be compared.

Until one of the above is completed and documented, the three-model historical evaluation remains **blocked** on dataset provenance.

---

## 8. Experiment register note

This investigation is recorded as a data-recovery attempt for the three-model workstream. No model evaluation was started. The frozen champion and prospective ledger remain untouched.

**Status:** Exact Stage 9 historical dataset **not recovered**. Fingerprint **not verified**. Next action requires owner decision (Option A, B or C above).
