# Continuation tree — Batch 004 (from Batch 003 / Experiment 075)

**NOT SOLVED.** Batch 003 closed the wrong-stream question, inventoried the
final blobs, tested the digit streams against them as keys and as positional
streams, re-examined the small-blob/#108 branch, and recorded the prime-basics
closure. Every branch below is conditional on the Batch 003 CI run. Read the
CI-produced `results/*.json` first — do not branch on pre-CI claims.

```text
BATCH 003 CI (repo tests + oracle guard set + 075 probes, C10 census in Phase 2)
|
|-- BRANCH 1 — PRIZE HIT (any exact target match in C04 / C05 / C06 reports)
|   `-- STOP all new families. Batch 004 = verification only:
|       re-derive the hit material in a fresh CI job via 074 oracle_verified,
|       confirm the producing probe's controls in the same report, confirm
|       C10 census counts. Record ONLY the fact of match + form + address +
|       serialization. This is the acceptance gate; the producing batch is
|       promoted per program §5.
|
|-- BRANCH 2 — PLAINTEXT-GATE PASS WITHOUT A PRIZE HIT (C04 or C05 records a
|   gate-passing structured plaintext; for C06 judge by padding validity +
|   verbatim scores — its scoring half cannot pass at ≤80 B by construction)
|   |-- Treat the plaintext as a candidate NEW INSTRUCTION, not a solution:
|   |   Batch 004 first re-verifies it (fresh CI re-run, controls incl.
|   |   C09's, inverse/planted confirmation of the exact rule).
|   |-- If re-verified: follow the plaintext's own instruction with a
|   |   pre-registered 10-agent batch; the rule that produced it becomes a
|   |   confirmed decoding step and Batch 003 is assessed for promotion.
|   `-- If it does not re-verify: record as a gate artefact in dead_ends.md
|       with the failing control named; proceed to Branch 4.
|
|-- BRANCH 3 — CONTROL FAILURE (any C04/C09 control fails, C05's planted XOR
|   is not recovered exactly, or C10 guard FAILs on any probe)
|   |-- The affected family's negative is INCONCLUSIVE, not negative.
|   |   Batch 004 first repairs the method (control or derivation-path
|   |   defect) and re-runs exactly that family in CI — nothing else new
|   |   until it returns a control-passing verdict.
|   |-- A C10 guard FAIL additionally freezes all 075 negatives that relied
|   |   on the offending probe until its re-run via oracle_verified.
|   `-- C10 census INCOMPLETE for paperwork reasons alone (missing/late
|       report, cf. B10 in Batch 002) is a fix-round item, not Branch 3.
|
`-- BRANCH 4 — ALL VERIFIED NEGATIVE (C04/C05/C06 hits 0, controls pass,
    C10 guard PASS + census COMPLETE, C01/C02/C03/C07 audits confirm)
    `-- Batch 004 — the digit-stream/final-blob branch at its pre-registered
        forms is then closed; record it in dead_ends.md (append-only).
        Remaining primary-supported programme, in priority order:
        |-- (a) The residual 16-column ORDER SIGNAL in even256 (072, after-Z
        |   conditional row p≈0.00065) still has no identified positional
        |   decoder — Batch 001 tested the primary-named forms; Batch 004
        |   may attack the order structure itself (statistics-first: refine
        |   the null, localise the signal by source span) BEFORE proposing
        |   any new decoder, per 072 CONTINUE §A discipline.
        |-- (b) The two digit streams' relationship to each other (LEAD91 vs
        |   TAIL570) beyond the forms tested in A07/B06/C04/C05 — only with
        |   a primary citation per A01's census discipline; no fitted
        |   offsets, no invented matrix shapes (073 A01: no primary shape,
        |   axis, or modulus exists).
        |-- (c) The Chain-4 / Cosmic combination logic (+, operand, 0x77
        |   markers, half/better) — only the parts anchored in primary
        |   bytes; the documented-only Chain-4 mystery blob (no bytes
        |   in-repo, C03) stays excluded until bytes exist.
        `-- A09/B10/C09/C10-style controls, the C10 oracle guard, and the
            verified oracle carry over unchanged; oracle_verified remains
            the ONLY permitted derivation path.
```

## Standing constraints for Batch 004

- Do not repeat: Batch 001 families (verified negative), B07's 8 rules and
  B08's 42 ops (closed, Dead End #47), C04's 392-combination frame, C05's
  640-output frame, C06's excluded combinations (arithmetic verdicts stand),
  the 072 prime bit-selection family, the 070 static bit-map census, the
  071 literal/bridge/source families, fitted offsets/masks/HD paths without
  new primary evidence.
- The wrong-stream question is CLOSED: [195:765] is the stream; the two
  corrected `region_analysis.json` values are recorded by C01/C02 — do not
  re-litigate, and do not build on the on-disk stale values (regeneration
  happens through the B09-fixed script in CI).
- TAIL source offsets are never reset; diagnostic cuts are controls, not
  instructions.
- A batch is promoted in the register only on a CI-verified promising
  discovery (program §5). Batches 001–003 are not promoted on pre-CI evidence.
