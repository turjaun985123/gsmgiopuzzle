# Experiment 079 — The Odd-Row Stream (Batch 007)

Date opened: 2026-11-30 · Status: **RUNNING** · Puzzle: **NOT SOLVED**

## Basis (CI-verified in Batch 006, run 46361671571 + fix round)

Every signal-carrying cell at census level is an **odd-row** cell:

- F02: column 9 × odd rows carries the signal in both objects
  (8 positions, Δ30.96, p = 0.0002, calibration clean).
- F03: D × odd rows in after_Z (25 positions, Δ37.5); B × odd col 9.
- F01: units U1 (25 mod 32 ⊂ col 9 odd) and U2 (22 mod 32) CONFIRMED
  under the amended criterion; U3/U4 unverifiable at their size.

Nobody has yet read the **odd rows as a stream**: 128 letters in
full256 — exactly the size of a plausible hidden stream, and long
enough for an acceptance-grade plaintext gate.

## Purpose

Extract the row-parity halves of the payload and treat them as
first-class objects: statistics, letter-bag composition, and full
readings (direct / A1Z26 / Bifid / oracle / gate / key material).
Row-level LOO on the full payload tests whether the odd rows alone
carry the whole signal.

## Rules

10 agents (G01–G10) · no local tests · CI-only · `oracle_verified.py`
only · F10-pattern guard (with both fixes) + census in phase 2.
