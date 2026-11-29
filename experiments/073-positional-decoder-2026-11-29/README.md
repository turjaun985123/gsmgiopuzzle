# Experiment 073 — Positional Decoder (Batch 001)

Date opened: 2026-11-29 · Status: **RUNNING** · Puzzle: **NOT SOLVED**

## Purpose

Test whether a **primary-supported, position-dependent** operation on the
original paired Bifid source (payload even256 + aligned B/C/D/E selector,
with exact TAIL source spans preserved) yields an exact prize-address match
or sustained structured plaintext — the Priority-1 open route from
experiment 072.

## Rules for this batch

- 10 agents (A01–A10), assignments in `agents/`, findings returned to the same files.
- No local tests. All execution/verification in GitHub Actions CI.
- Pre-registered hypotheses and parameters in `PROTOCOL.md` — no post-hoc
  parameter fitting without logging it as a new hypothesis.
- Not called a "wave" unless a promising discovery is CI-verified.

## Index

| File | Contents |
|---|---|
| `PROTOCOL.md` | Hypotheses, parameters, controls, acceptance gates |
| `BATCH_LOG.md` | Chronological batch log |
| `agents/A01.md` … `A10.md` | Per-agent assignment + findings |
| `hypotheses/` | Per-hypothesis records |
| `scripts/` | Batch probe scripts (CI only) |
| `results/` | CI-produced result JSONs |
| `REPORT.md` | Batch report (at close) |
| `CONTINUE.md` | Next route tree (at close) |
