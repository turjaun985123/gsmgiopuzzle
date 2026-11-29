# Batch Log — Batch 003 / Experiment 075

| Time (+06) | Event |
|---|---|
| 2026-11-29 21:41 | Batch 002 CI run 46279764748 SUCCESS (19s): census **COMPLETE**, controls pass — Batch 002 fully closed; Batch 001 negatives verified |
| 2026-11-29 21:41 | Batch 003 opened per 074 CONTINUE branches 3+4: wrong-stream rerun, digit-stream/final-blob branch, prime-basics closure, root-docs record |
| — | Coordinator + 10 agents launched |
| 2026-11-29 21:46 | Coordinator + **10 agents actually ran** (C01–C10, parallel batch), all returned. Files: agents/C01–C10.md; scripts/ 9 probes (c01, c02, c03, c04, c05, c06, c07, c09, c10 — C08 records task, no probe, reason in C08.md); root appends: discoveries.md #78 + evidence.md CLM-049 (C08), dead_ends.md #47 (C07), all append-only, dated 2026-11-29 |
| 2026-11-29 21:46 | Synthesis written: REPORT.md (per-agent table, exact counts, C02 changed-conclusions list, ci.yml recommendation) + CONTINUE.md (Batch 004 route tree). Headline pre-CI results: C02 changed conclusions are value-only corrections, NO new decoding step opened; C04 392 declared / 156 applicable attempts; C05 640 outputs; C06: #108 unchanged, A+z+B is the sole included combination (12 attempts); C10 census must run in Phase 2 |
| — | Consolidated push by parent; CI verdict pending |
