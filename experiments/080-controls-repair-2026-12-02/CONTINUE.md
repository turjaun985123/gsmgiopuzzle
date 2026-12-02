# Continuation tree — Batch 009 (from Batch 008 / Experiment 080)

**NOT SOLVED.** Batch 008 was the Branch 6 repair batch for Batch 007's
failed G09 controls gate: a diagnosis audit (H01), two repaired plants
(concentrated H02, cell-shaped H03), a delta-profile shape analysis
(H04), the G06 question re-run under a contrast instrument (H05), the
G07 cell readings re-run (H06), cell key material (H07), an even-stream
anatomy (H08), meta-controls across all instruments (H09), and the
oracle guard + census (H10). Every branch below is conditional on the
Batch 008 CI run. Read the CI-produced `results/*.json` first — do not
branch on pre-CI claims, including the expectations recorded in
REPORT §1/§2. Batch 007 stays OPEN until Branch 2's conditions are met.

```text
BATCH 008 CI (repo tests + oracle guard set + 080 probes, H10 census in Phase 2)
|
|-- BRANCH 1 — PRIZE HIT (any exact target match in H06 hits[])
|   `-- STOP all new families. Batch 009 = verification only:
|       re-derive the hit material in a fresh CI job via 074
|       oracle_verified, confirm H06's controls (incl. the planted
|       cell-set control) in the same report, confirm H10 census
|       counts. Record ONLY the fact of match + derivation form +
|       address + serialization. This is the acceptance gate; the
|       producing batch is promoted per program §5.
|
|-- BRANCH 2 — GATE-PASSING PLAINTEXT WITHOUT A PRIZE HIT (an H07
|   attempt is padding-valid AND passes the C04 gate)
|   |-- Treat the plaintext as a candidate NEW INSTRUCTION, not a
|   |   solution: Batch 009 first re-verifies it (fresh CI re-run,
|   |   H07's controls incl. the causality known decrypt, inverse/
|   |   planted confirmation of the exact rule).
|   |-- If re-verified: follow the plaintext's own instruction with a
|   |   pre-registered 10-agent batch; the producing rule becomes a
|   |   confirmed decoding step and promotion is assessed.
|   `-- If it does not re-verify: record as a gate artefact in
|       dead_ends.md with the failing control named; proceed to the
|       applicable branch below.
|
|-- BRANCH 3 — CONTROLS PASS, BATCH 007 CLOSES (H01 verdict =
|   PLANT_DESIGN_DEFECT; H02 controls.all_pass; H03 controls.all_pass;
|   H09 controls.all_pass; H10 guard PASS + census COMPLETE)
|   |-- Batch 007 (079) CLOSES with this batch's re-run verdicts
|   |   replacing its inconclusive ones: the G06 question is answered
|   |   by H05 (criteria A and B), the G07 readings by H06, the cell
|   |   key material by H07. Update the 079 REPORT/register row in the
|   |   same push that closes 080. Batch 007 is NOT promoted (no hit,
|   |   no verified plaintext); its closing verdicts are whatever
|   |   H05/H06/H07 returned.
|   `-- Batch 009 then follows the FIRST applicable structural
|       branch below (4, 5, or 6) using H04/H05/H08's CI verdicts as
|       its pre-registration. If none applies, Branch 7.
|
|-- BRANCH 4 — SHAPE VERDICT (H04 shape_verdict, controls valid)
|   |-- CONCENTRATED: the real structure sits in a few rows. Batch
|   |   009 = a decoder/statistics batch restricted to concentrated
|   |   row sets named by the real profile (H05's per-row table +
|   |   H04's metrics are the pre-registration): readings of the
|   |   top rows' joint stream and their complements, primary forms
|   |   only, planted concentrated controls first.
|   |-- CELL: the real structure is cell-shaped (like col 9 x odd).
|   |   Batch 009 = a cell-level decoder batch on the census cells
|   |   (078 F02/F03 cells + H06's sets), incl. cell-interleave and
|   |   cell-key constructions NOT already enumerated in 077-080,
|   |   each stated before any run.
|   |-- DISTRIBUTED: the real profile matches the distributed plant
|   |   after all. Batch 009 follows 079 CONTINUE Branch 3 (order as
|   |   the carrier: sorting permutations, rank sequences,
|   |   order-derived byte forms on the odd/even halves),
|   |   restricted to primary-supported constructions.
|   `-- NONE: no plant shape matches. The row-delta profile shape
|       programme is exhausted; record it and proceed to Branch 7
|       (or Branch 5/6 if they apply).
|
|-- BRANCH 5 — CONTRAST VERDICT (H05 criterion B, calibration clean)
|   |-- Odd dominance SUPPORTED in an object (one-sided p < 0.025):
|   |   the odd half of THAT object is a validated carrier at stream
|   |   level (not row level). Batch 009 restricts to contrast-guided
|   |   sets of that object: odd-half positions weighted by their
|   |   rows' deltas, readings + key material on those sets only,
|   |   forms not already enumerated.
|   |-- Odd dominance REFUTED in both objects (p >= 0.025 both, with
|   |   criterion A also not confirming): the odd-row framing is
|   |   closed at every level — stream (079), row (079/080), contrast
|   |   (080). Record in dead_ends.md; Batch 009 follows Branch 4's
|   |   shape verdict or Branch 7.
|   `-- Mixed (one object each way): Batch 009 works only in the
|       supported object; the refuted object's parity framing closes.
|
|-- BRANCH 6 — EVEN-STREAM LOCALISATION (H08 carrying units with
|   calibration clean, all units >= 3 positions)
|   `-- The even stream carries a localised structure of its own.
|       Batch 009 = readings + key material restricted to H08's
|       carrying units and their intersections with the 076/078 sets
|       (columns {4,9}, classes {B,D}, census cells), primary forms
|       only, planted controls first. Degenerate (<=2 position) units
|       are never standalone sets. If H08 localises nowhere, the even
|       stream's p = 0.00630 is recorded as an unexplained weak
|       statistic and this branch does not fire.
|
|-- BRANCH 7 — CONTROL / INTEGRITY FAILURE, AGAIN (any of: H01
|   verdict = DIAGNOSIS_NOT_REPRODUCED; H02/H03/H09 controls fail;
|   H06/H07 controls fail or exit 1; H10 guard FAIL)
|   |-- The affected family is INCONCLUSIVE, not negative. Batch 009
|   |   repairs and re-runs exactly that family — nothing else new
|   |   until it returns a control-passing verdict. If H01's verdict
|   |   is DIAGNOSIS_NOT_REPRODUCED, Batch 009 first re-derives the
|   |   079 failure from scratch (the batch premise is void).
|   `-- H10 census INCOMPLETE for paperwork reasons alone (absent
|       pinned field, missing/late report, declared-vs-executed
|       shortfall) is a fix-round item, not Branch 7.
|
`-- BRANCH 8 — ALL VERIFIED NEGATIVE (controls pass per Branch 3,
    H06 hits 0, H07 gate passes 0, H04 shape NONE or its branch
    exhausted, H05 contrast refuted or its sets exhausted, H08 no
    localisation)
    `-- The parity/cell/repair programme is exhausted at its
        pre-registered levels: record in dead_ends.md (append-only)
        that the odd/even streams, census cells, cell readings and
        cell key material yield no decodable reading under any
        primary-supported form tested in Batches 001-008, joining the
        closed nested structure (columns {4,9} / classes {B,D} /
        residues {25,22} mod 32, {54} mod 64). Batch 009 then follows
        the 076 Branch 6 route: a fresh A01-style primary census to
        identify the next primary-supported programme, with the SHA
        operand and the 91/472/479 interpretation still open per 072
        CONTINUE §B. A09-style controls, the oracle guard, and the
        verified oracle carry over unchanged; oracle_verified remains
        the ONLY permitted derivation path.
```

## Standing constraints for Batch 009

- Do not repeat: all Batch 001–007 families at their enumerated
  parameters (see 079 CONTINUE), and now H02's concentrated plant,
  H03's cell plant, H05's contrast at seed 20261210, H06's 4 sets at
  their recorded forms, H07's 144 attempts, H08's 28 units, and H09's
  pass matrix — whatever CI returns, the pre-registration is the
  scope; no re-cutting, no new groupings of the same positions
  without new primary evidence.
- Plant/criterion parameters changed by any repair are recorded in
  the agent file BEFORE the run (080 rule); no threshold loosening
  after the fact, ever.
- Row conventions (079 REPORT §3) still apply: parity **streams**
  count rows within the object; **row LOO** on after_Z uses original
  row indices. Any Batch 009 cut states its convention first.
- Degenerate units of ≤2 positions are never standalone evidence.
- The mod-128 residue ladder stays closed; there is no mod-256 level.
- TAIL source offsets are never reset; diagnostic cuts are controls,
  not instructions. The 16-column representation is exploratory in
  origin — its p-values are local evidence, never to be multiplied
  across nested cuts or null models.
- SciPy, base58 and coincurve are NOT CI dependencies: probes copy
  machinery verbatim (or guard imports) and build inputs stdlib-only.
- A batch is promoted in the register only on a CI-verified promising
  discovery (program §5). Batches 001–003 and 005 are not promoted;
  Batch 004 was promoted on its CI-verified localisation; Batch 007
  closes only via Branch 3 above and is not promoted by closing.
