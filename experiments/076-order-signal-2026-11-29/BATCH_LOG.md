# Batch Log — Batch 004 / Experiment 076

| Time (+06) | Event |
|---|---|
| 2026-11-29 21:52 | Batch 003 closed CI-verified (run 46280774435 SUCCESS, census COMPLETE, guard PASS; all verified negative — Branch 4) |
| 2026-11-29 21:52 | Batch 004 opened per 075 CONTINUE Branch 4: order-signal localisation (statistics-first), LEAD91↔TAIL570 (citation-gated), Chain-4/Cosmic primary-bytes logic |
| — | Coordinator + 10 agents launched |
| 2026-11-29 21:56–22:00 | All 10 agents returned (10/10 actual): D01 Dead End #48 appended + record-check probe; D02 statistics reproduction + refined null probe; D03 8-span localisation probe; D04 column/class LOO localisation probe; D05 citation census probe (58 primary files, 26 terms, pre-CI expectation NOT CITED); D06 stream-relations probe (8 families, 28 oracle checks); D07 Chain-4/Cosmic census probe (27 targets; 0x77 at payload offsets 589/858/1263 read-verified); D08 Cosmic combinations probe (payload halves only — no external operand anchorable; 6 combinations); D09 controls probe (4 controls); D10 oracle guard + explicit-expectation census probe |
| 2026-11-29 22:00 | Coordinator synthesis: REPORT.md + CONTINUE.md written. Two aligning edits made and documented (REPORT §3, agents/D03.md, agents/D04.md): D03 SciPy import made optional (SciPy is not a CI dependency — probe would have died in CI); D04 fallback inputs replaced with a stdlib-only re-expression of 070 probe.inputs() (original fallback needed base58/coincurve, also not CI dependencies). No counts/seeds/thresholds changed |
| 2026-11-29 22:00 | Files: agents/D01–D10.md (10), scripts/d01–d10 (10 probes), REPORT.md, CONTINUE.md, dead_ends.md +Dead End #48 (D01). results/ empty until CI. CI = pending (parent applies the ci.yml change in REPORT §5 and pushes) |
