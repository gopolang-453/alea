# 2019–20 date discrepancy reconciliation

**Checked:** 16 December 2026  
**Branch:** `research/draw-mathematical-alternatives`

## Findings

1. The committed Stage 15 pipeline audit (`ALEA_DATA_PIPELINE_AUDIT.md`) states that 66 2019–20 upstream dates were shifted by one year before insertion into the historical SQLite store. It records 2,660 fixtures and historical store fingerprint prefix `37afdac1`.
2. The Stage 14 root-cause report describes a controlled date-shift reconstruction, but explicitly says the original 2,770-row training snapshot was unavailable and the experiment was **not** an exact historical replay.
3. The current archived OpenFootball 2019–20 JSON contains 380 fixtures. The current parser's season-window rule produces zero corrections on this archived copy. Its dates are already inside the 2019–20 window.
4. The prior committed importer at `1e75358f97650b0fd0bec802575c6c93a9b8354f` already contained the generic one-year correction rule. That commit did not include the raw 2019–20 JSON or a per-fixture correction manifest.
5. The current research branch tree does not contain the original 66-row correction manifest or the historical 2,660-row SQLite database. The old Stage 15 audit says the manifest was committed, but its exact file path/content cannot be recovered from the current branch tree or the inspected historical commit tree.

## Reconciliation conclusion

**Confirmed:** the historical pipeline audit recorded 66 year corrections, and the currently archived raw JSON produces zero corrections.

**Likely explanation, not proven:** the OpenFootball source file changed between the historical Stage 15 import and the current archive; the current source appears to contain already-corrected dates. The original source bytes/hash and fixture-keyed 66-row manifest are not available in the inspected Git history, so this cannot be proven record by record.

**Not done:** the old 66 corrections have not been blindly applied to the current archive. Doing so would move already-correct dates into the wrong season.

## Historical fingerprint

The full fingerprint recorded in the Stage 15 reproduction report is:

`37afdac1f532b27ec0009e1c754957b400a380f816b4e48adc23f165cf746f9b`

That fingerprint is a historical reference, not a fingerprint reproduced by the current build. The prior provisional rebuild fingerprint `434d70df29c6eceff799166046afbde7744f55953ed29d70ebf257e943bc6613` was reported by a separate agent but has not yet been independently reproduced in this execution.

## Next action

Use the current source archive as-is, retain the explicit correction rule as a fail-closed guard, and compare the final rebuilt store's fixture keys and fingerprint against the historical reference where possible. Any remaining difference must be documented; do not fabricate the missing original manifest.
