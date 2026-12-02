# Experiment 080 — Branch 6 Repair: Plants, Instruments, Gated Re-runs (Batch 008)

Date opened: 2026-12-02 · Status: **RUNNING** · Puzzle: **NOT SOLVED**
Batch 007 (079) is **OPEN** — its readings are inconclusive until this
batch's controls pass.

## Diagnosis (from run 46362634775's artifact, read before this batch)

G09's P2 failed because the plant was **distributed**: the 128 largest
letters ascending across all 8 odd rows. Row-LOO flagged **all 16 rows**
(even rows Δ90–106) while both negative controls flagged none. Row-LOO
localises only *concentrated* structure; for a two-half distributed
plant every row is load-bearing. The assertion was unsatisfiable for
that plant shape — a control-design defect, not machinery noise.

## Purpose

1. Repair the plants: concentrated (2 odd rows) and cell-shaped
   (column 9 × odd rows) plants for which the assertions are
   satisfiable; re-run the G09 family until all_pass.
2. Review the G06 instrument: compare the REAL payload's row-LOO delta
   profile against the distributed / concentrated / cell plant
   profiles — the profile shape is itself evidence about the real
   structure's shape.
3. Re-run the gated families (G06 question, G07 cell readings, cell
   key material) under repaired controls so Batch 007's questions get
   valid verdicts.

## Rules

10 agents (H01–H10) · no local tests · CI-only · `oracle_verified.py`
only · changed plant parameters recorded in the agent files BEFORE
the run (binding) · no Batches 001–006 families, no G01–G05/G08
re-runs at enumerated parameters.
