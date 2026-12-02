# Protocol — Batch 008 / Experiment 080

## Assignments

| Agent | Assignment |
|---|---|
| H01 | Diagnosis audit: re-derive the diagnosis from run 46362634775's committed G09 report (all-16-rows flagged; negatives clean; planted full statistic 1553.9 vs real 415.0); verdict: plant defect vs machinery defect, with the numbers |
| H02 | G09 repair I — concentrated plant: exactly 2 odd rows (rows 5 and 9, fixed in advance) receive the largest bag letters ascending; remaining odd rows filled from the same shuffled bag (homogeneous). Assertions unchanged in form: carrying rows == planted rows exactly; negatives clean |
| H03 | G09 repair II — cell-shaped plant: only column 9 × odd rows (8 positions) receive extreme letters ascending; F02-pattern cell census (64 cells) must flag exactly that cell; row-LOO behaviour on this plant recorded (expected: diffuse — documenting the instrument's limit) |
| H04 | Delta-profile shape analysis: real payload's row-LOO deltas (from G06's committed report) vs the three plant profiles (distributed from 079 artifact, concentrated + cell from H02/H03 constructions, computed in-CI); profile-similarity verdict per shape |
| H05 | G06 re-run under repaired instrument: row-LOO with a pre-registered CONTRAST criterion (odd-row delta sum vs even-row delta sum, permutation-tested directly) instead of per-row Bonferroni only; report both criteria on the real payload |
| H06 | G07 re-run: cell readings (col9×odd 8, D×odd 25, B×odd col9 3) standalone + joint interleave (S1 letters interleaved with S2 letters in row order), direct/A1Z26/oracle/word scoring — under this batch's repaired controls |
| H07 | Cell key material: S1/S2/S3 + joint interleave as passwords (E07 forms) vs the 6 C03 blobs |
| H08 | Even-stream anatomy: full256 even stream carried p = 0.00630 in G01 — localise it (columns/classes/parity LOO within the even stream, D04 pattern, Bonferroni-managed) |
| H09 | Meta-controls: the repaired H02/H03 plants run through the H05 contrast instrument and the F02 cell census — every instrument must pass on every plant shape it claims to measure; shuffled payload clean on all |
| H10 | Oracle guard (G10 pattern, both fixes intact) + explicit-expectation census, phase 2 |

## Acceptance gates

Program gates unchanged. Batch 007's questions (G06 expectation, G07
readings) receive valid verdicts only from this batch's re-runs.

## Exclusions

Batches 001–006 at enumerated parameters; G01–G05, G08 re-runs;
threshold loosening after the fact (any criterion change is
pre-registered in the agent file before execution).
