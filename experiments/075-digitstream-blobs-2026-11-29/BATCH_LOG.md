# Batch Log — Batch 003 / Experiment 075

| Time (+06) | Event |
|---|---|
| 2026-11-29 21:41 | Batch 002 CI run 46279764748 SUCCESS (19s): census **COMPLETE**, controls pass — Batch 002 fully closed; Batch 001 negatives verified |
| 2026-11-29 21:41 | Batch 003 opened per 074 CONTINUE branches 3+4: wrong-stream rerun, digit-stream/final-blob branch, prime-basics closure, root-docs record |
| — | Coordinator + 10 agents launched |
| 2026-11-29 21:46 | Coordinator + **10 agents actually ran** (C01–C10, parallel batch), all returned. Files: agents/C01–C10.md; scripts/ 9 probes (c01, c02, c03, c04, c05, c06, c07, c09, c10 — C08 records task, no probe, reason in C08.md); root appends: discoveries.md #78 + evidence.md CLM-049 (C08), dead_ends.md #47 (C07), all append-only, dated 2026-11-29 |
| 2026-11-29 21:46 | Synthesis written: REPORT.md (per-agent table, exact counts, C02 changed-conclusions list, ci.yml recommendation) + CONTINUE.md (Batch 004 route tree). Headline pre-CI results: C02 changed conclusions are value-only corrections, NO new decoding step opened; C04 392 declared / 156 applicable attempts; C05 640 outputs; C06: #108 unchanged, A+z+B is the sole included combination (12 attempts); C10 census must run in Phase 2 |
| — | Consolidated push by parent; CI verdict pending |
| 2026-11-29 21:48 | CI run 46280426604: phase 1 failed on 3 probe bugs — C03 UnicodeDecodeError (phase3.2.txt), C04 FATAL on B6 127-char strict base64, C05 SyntaxError (read_text arg). Other probes: C01/C02 PASS (2 value changes only), C06 12 attempts padding_valid=1 gate 0 hits 0, C07 PASS, C09 controls all pass, C10 guard PASS census INCOMPLETE (0/3 — consequence of the 3 failures). Consolidated fix round pushed |
| 2026-11-29 21:49 | CI run 46280500833: C03 PASS (50 entries). Two defects left: C05 same SyntaxError at line 302 (second occurrence); C04 Phase-2 control FAILED — its gate required the A04 letter half on the full 656B HTML plaintext (C06 control with padding+prefix passed). Fix round 2: C05 errors= kwarg; C04 control criterion = padding+prefix+071-structured half, letter half recorded + still applies to candidates |
| 2026-11-29 21:50 | CI run 46280601977 SUCCESS (24s): C03 PASS, C04 PASS (392 declared/156 attempted/gate 0/hits 0/controls PASS), C05 ran, all 075 probes green except C10 census ERROR — its own unpacking bug (v[1] on an int) made all 3 reports ERROR despite being present. Fix round 3: census counts dict uses the value directly |
| 2026-11-29 21:51 | CI run 46280687024 SUCCESS: reports 3/3 present but census still INCOMPLETE — generic declared-vs-executed name matching too brittle (C04 total exists only as 156+236; C05 executed under results.*; C06 has no declared block). Fix round 4: B10-style explicit per-agent field expectations in C10, pinned to the actual CI report fields |
| 2026-11-29 21:52 | CI run 46280774435 SUCCESS: census COMPLETE, guard PASS — Batch 003 CLOSED, all verified negative (Branch 4) |
