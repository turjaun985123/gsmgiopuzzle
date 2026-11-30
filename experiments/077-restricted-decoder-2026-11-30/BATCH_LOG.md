# Batch Log — Batch 005 / Experiment 077

| Time (+06) | Event |
|---|---|
| 2026-11-30 11:02 | Batch 004 closed CI-verified (run 46352374387 SUCCESS): structure localisation — columns 4/9, classes B/D; first PROMISING DISCOVERY, promoted in the register |
| 2026-11-30 11:02 | Batch 005 opened per 076 CONTINUE Branch 2: positional decoder restricted to the localised sets |
| 2026-11-30 11:03 | Coordinator + 10 agents launched (E01–E10) |
| 2026-11-30 11:08 | All 10 agents returned (actual count 10/10). Files: agents/E01.md–E10.md; scripts/e01_extraction_census.py, e02_direct_readings.py, e03_bifid_readings.py, e04_order_readings.py, e05_column_pair.py, e06_class_restricted.py, e07_key_material.py, e08_second_order.py, e09_controls.py, e10_oracle_guard_census.py. No local execution; no commit/push by coordinator |
| 2026-11-30 11:08 | Declared scope: E01 14 subsequences (lengths agreed identically by E01/E02/E03/E06/E07); E02 28 streams / 58 oracle materials; E03 112 Bifid outputs; E04 126 word checks; E05 8 streams; E06 4 streams / 16 Bifid outputs; E07 504 AES attempts; E08 6 cases × 10,000 perms (residual threshold p < 0.008333, deeper LOO conditional); E09 planted controls (intersection = 12 positions); E10 guard (28 patterns) + explicit census (pinned 28 / 112 / 504) |
| 2026-11-30 11:08 | Synthesis written: REPORT.md (per-agent table, headline CI questions, reconciliation notes incl. the A09 ≥128-char gate caveat and E09's disclosed gate adaptation) + CONTINUE.md (Batch 006 route tree, Branches 1–5). Register row updated — CI still pending (parent applies the ci.yml change in REPORT §5 and pushes) |
| 2026-11-30 11:18 | CI run 46357801565 SUCCESS (66s): E01-E09 all executed, hits 0 everywhere, E08 RESIDUAL localised deeper (mod-32 residues 25/22, mod-64 residue 54); E10 guard/census defects root-caused (V7 alias false positive + design-constant comparison) — fix round pushed |
| 2026-11-30 11:32 | Fix run 46358969878 SUCCESS: E10 guard PASS, census COMPLETE — Batch 005 CLOSED all-verified; Batch 006 = Branch 3 (deeper residues + row-parity axis) |
