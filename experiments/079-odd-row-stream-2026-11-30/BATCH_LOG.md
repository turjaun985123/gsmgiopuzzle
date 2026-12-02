# Batch Log — Batch 007 / Experiment 079

| Time (+06) | Event |
|---|---|
| 2026-11-30 11:46 | Batch 006 first CI run 46361671571 FAILURE (F01 calibration exposed its own criterion flaw; fix round in the same push as this scaffold) |
| 2026-11-30 11:46 | Batch 007 opened on the convergent Batch 006 structure: every carrying cell is odd-row — read the odd-row stream itself |
| — | Coordinator + 10 agents launched |
| 2026-11-30 11:52 | Coordinator dispatched 10 agents (G01–G10) in one parallel batch; **10 / 10 returned** |
| 2026-11-30 11:52 | Returns: G01 census (4 streams pinned; full256 128/128, after_Z within-object 99/112); G02 odd readings (4 streams, 8 materials, ≤32 comparisons, 2 gate-asserted); G03 even readings (same battery); G04 Bifid (32 outputs pinned); G05 bags (α = 0.0125 pre-registered, 200-split calibration); G06 row LOO (rows_full256 = 16 pinned; expectation verbatim pre-registered); G07 cells (S1 = 8, S2 = 25, S3 = 3 sub-evidence; unions collapse to identities — REPORT §3); G08 key material (144 attempts pinned); G09 planted controls (P1/P2/N1/N2 + fixture + C0–C2); G10 guard + census (F10 diff-verified, both fixes intact; pinned 4/16/144) |
| 2026-11-30 11:52 | Reconciliation recorded in REPORT §3: two after_Z row conventions (streams = within-object; G06 LOO = original rows); G07 unions are cross-checks, not new scope; gate-grade readings are full256-only |
| 2026-11-30 11:52 | Synthesis written: REPORT.md + CONTINUE.md (Batch 008 route tree, Branches 1–7); ci.yml verified — 079 already wired by parent (phase 1 except g10, G10 in phase 2, artifact renamed), no change needed; register row updated (CI pending) |
| 2026-12-02 12:50 | CI run 46362634775 FAILURE (G09 P2): Batch 007 OPEN, readings inconclusive; diagnosis from artifact — plant distributed, LOO cannot localise it; Batch 008 = Branch 6 repair |
