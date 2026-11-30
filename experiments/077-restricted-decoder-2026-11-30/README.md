# Experiment 077 — Restricted Positional Decoder: Columns {4,9} × Classes {B,D} (Batch 005)

Date opened: 2026-11-30 · Status: **RUNNING** · Puzzle: **NOT SOLVED**

## Basis (CI-verified in Batch 004, run 46352374387)

076 CONTINUE Branch 2 — the order signal **localised**:

- Columns (position mod 16 in the 256-payload): **9** in both objects
  (p = 0.0002, the permutation floor), **4** in after_Z (p = 0.0013).
- Selector classes: **B** and **D** in both objects.
- No span localisation (D03) — the structure is strided (mod 16), not
  contiguous. Refined null: full256 p = 0.00070, after_Z p = 0.00090.
- All methods validated by planted controls (D09 all pass).

## Purpose

Test whether the letters at the localised positions — columns {4,9},
classes {B,D}, and their intersection — form a decodable subsequence:
extract them in order and apply only primary-supported readings
(direct/A1Z26 forms, the established Bifid machinery, oracle-checked
32-byte readings, the structured-plaintext gate). No new decoder shapes
beyond the localised restriction; no fitted offsets.

## Rules

10 agents (E01–E10) · no local tests · CI-only · `oracle_verified.py`
(074) is the only derivation path, guard-enforced · this batch follows
the programme's first promising discovery — it is still not called a
wave unless it converts (prize hit or control-verified plaintext).

## Index

`PROTOCOL.md` · `BATCH_LOG.md` · `agents/E01–E10.md` · `scripts/` ·
`results/` · `REPORT.md` (at close) · `CONTINUE.md` (at close)
