# Experiment 078 — Deeper Residues + Row-Parity Axis (Batch 006)

Date opened: 2026-11-30 · Status: **RUNNING** · Puzzle: **NOT SOLVED**

## Basis (CI-verified in Batch 005, runs 46357801565 + 46358969878)

077 CONTINUE Branch 3 — E08's residual localisation:

- Classes-only residual: full256 p = 0.0080, after_Z p = 0.0040.
- Signal-carrying sub-columns: **25 mod 32** (both objects), **22 mod 32**
  and **54 mod 64** (after_Z). Note the pattern: 25 mod 32 = column 9 on
  odd rows; 54 mod 64 → 22 mod 32 → column 6. Both encode a **row-parity
  bit** — the structure may be column × row-parity, not column alone.
- Position counts per residue are tiny (2–4): this batch verifies before
  it decodes.

## Purpose

1. Independently verify E08's deeper units (fresh seed + exact tests).
2. Census the full column × row-parity grid (16 columns × 2 parities ×
   classes) under the refined null — pre-registered, Bonferroni-managed.
3. Readings on the union set (Batch 004 columns ∪ Batch 005 residues)
   and on residue-ordered extractions, primary forms only.

## Rules

10 agents (F01–F10) · no local tests · CI-only · `oracle_verified.py`
only · E10/D10 guard pattern (with the alias fix) in phase 2.
