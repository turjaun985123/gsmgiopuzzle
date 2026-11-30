# Batch Log — Batch 006 / Experiment 078

| Time (+06) | Event |
|---|---|
| 2026-11-30 11:32 | Batch 005 closed CI-verified (runs 46357801565 + 46358969878 SUCCESS; E10 guard PASS, census COMPLETE) |
| 2026-11-30 11:32 | Batch 006 opened per 077 CONTINUE Branch 3: deeper residues {25,22} mod 32, {54} mod 64 + row-parity axis |
| — | Coordinator + 10 agents launched |
| 2026-11-30 11:42 | All 10 agents returned (actual count 10/10): F01 unit verification (4 units, fresh seed 20261130, 20,000 perms + exact enumeration, pre-registered CONFIRMED/NOT CONFIRMED criterion); F02 column × parity census (64 cells, α = 0.00078125); F03 class × parity (16 cells, α 0.003125) + three-way subset (48 cells, α ≈ 0.0010417); F04 union census (declared sizes 135/110); F05 union readings (20 readings, ≤96 comparisons); F06 residue-ordered readings (10 streams, ≤96 comparisons); F07 key material (288 attempts, pinned); F08 third-order statistics (2 union cases, threshold 0.025, conditional mod-128 step); F09 planted parity controls (c* = 5, odd rows, class B; assertions P1/P2/N1/N2 + C0–C2); F10 guard + census (E10 pattern, both fixes carried; pinned F01 = 4, F02 = 64, F07 = 288) |
| 2026-11-30 11:42 | Coordinator reconciliation (pre-CI, recorded in REPORT §3): F05/F08 as written took residue terms without the full class restriction, diverging from F04/F07's union; aligned both scripts (+ F05.md/F08.md notes appended) to the F04 definition — union = cols {4,9} ∪ classes {B,D} as a set (135/110); F04 census is the CI cross-check arbiter |
| 2026-11-30 11:42 | Synthesis written: REPORT.md (per-agent table, headline CI questions, exact ci.yml recommendation), CONTINUE.md (Batch 007 route tree, Branches 1–7). CI = pending — awaiting parent push |
| 2026-11-30 11:46 | CI run 46361671571 FAILURE (F01 honest control failure): U1/U2 CONFIRMED, U3/U4 degenerate; F02 col9 x odd rows in both objects; F03 all carrying cells odd-row; F01 criterion fix round pushed; Batch 007 = odd-row stream |
