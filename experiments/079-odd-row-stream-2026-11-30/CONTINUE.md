# Continuation tree — Batch 008 (from Batch 007 / Experiment 079)

**NOT SOLVED.** Batch 007 treated the row-parity halves of the payload as
first-class objects: extraction census + stream statistics (G01),
direct/A1Z26 readings of the odd stream (G02) and the even stream
(G03), Bifid readings of both (G04), letter-bag composition (G05),
row-level leave-one-out (G06), readings of the F02/F03 census cells
(G07), parity streams as key material (G08), planted parity controls
(G09), and the oracle guard + census (G10). Every branch below is
conditional on the Batch 007 CI run. Read the CI-produced
`results/*.json` first — do not branch on pre-CI claims, including the
expectations recorded in REPORT §1/§2. Read G06's after_Z table in
original-row coordinates (REPORT §3) and remember that only the
full256 parity streams are gate-grade.

```text
BATCH 007 CI (repo tests + oracle guard set + 079 probes, G10 census in Phase 2)
|
|-- BRANCH 1 — PRIZE HIT (any exact target match in G02 / G03 / G04 / G07 hits[])
|   `-- STOP all new families. Batch 008 = verification only:
|       re-derive the hit material in a fresh CI job via 074
|       oracle_verified, confirm the producing probe's controls in the
|       same report, confirm G10 census counts. Record ONLY the fact
|       of match + derivation form + address + serialization. This is
|       the acceptance gate; Batch 007 is promoted per program §5.
|
|-- BRANCH 2 — GATE-PASSING PLAINTEXT WITHOUT A PRIZE HIT (a G02/G03
|   full256 stream reading passes the verbatim A09 gate, a G04 full256
|   output passes the gate, or a G08 attempt is padding-valid AND
|   passes the C04 gate)
|   |-- Treat the plaintext as a candidate NEW INSTRUCTION, not a
|   |   solution: Batch 008 first re-verifies it (fresh CI re-run,
|   |   controls incl. G09's planted machinery control and the
|   |   producing probe's controls, inverse/planted confirmation of
|   |   the exact rule).
|   |-- If re-verified: follow the plaintext's own instruction with a
|   |   pre-registered 10-agent batch; the producing rule becomes a
|   |   confirmed decoding step and Batch 007 is assessed for promotion.
|   `-- If it does not re-verify: record as a gate artefact in
|       dead_ends.md with the failing control named; proceed to the
|       applicable branch below.
|
|-- BRANCH 3 — STRUCTURE CONFIRMED, NO READING (G06
|   expectation_confirmed = true, G01's odd streams tail / even
|   streams not, G05 bags do NOT differ, all readings hits 0 / gates 0,
|   controls pass)
|   `-- The odd-row structure is purely ORDINAL: same letters, ordered
|       differently. Batch 008 = a pre-registered batch on the ORDER
|       itself as the carrier — e.g. the permutation that sorts the
|       odd-row stream, rank sequences, and order-derived byte forms,
|       restricted to primary-supported constructions stated before
|       any run, with planted controls first and oracle_verified only.
|       No fitted offsets; no re-reading of the streams under the
|       G02-G04 forms (closed at their enumerated parameters).
|
|-- BRANCH 4 — BAGS DIFFER (G05 bags_differ = true for either object,
|   calibration in range)
|   `-- The parity split is COMPOSITIONAL as well as ordinal. Batch
|       008 restricts to the positions of the differing letters G05
|       names (that census output is the pre-registration): readings
|       and statistics on exactly those positions and their complement,
|       primary-supported forms only, planted controls first. No other
|       new cuts.
|
|-- BRANCH 5 — G06 EXPECTATION FAILS (expectation_confirmed = false
|   with calibration clean: even rows carry signal too, or carrying
|   rows are not odd, or delta sums do not concentrate)
|   `-- The odd-row framing is wrong at row level despite the census
|       cells. Batch 008 re-censuses at exactly the level G06's table
|       names (the carrying rows / delta pattern in its JSON are the
|       pre-registration) — no other groupings. If G06's table names
|       nothing (no carrying rows at all), the row level is exhausted
|       and Batch 008 follows Branch 7.
|
|-- BRANCH 6 — CONTROL / INTEGRITY FAILURE (G09 any assertion fails —
|   G01/G06 machinery inconclusive; G08 controls exit 1 — all 144
|   attempts VOID; G01 reproduction/partition failure; G02/G03/G04/G07
|   control failure; G10 guard FAIL)
|   |-- The affected family's result is INCONCLUSIVE, not negative.
|   |   Batch 008 first repairs the method and re-runs exactly that
|   |   family in CI — nothing else new until it returns a
|   |   control-passing verdict.
|   `-- G10 census INCOMPLETE for paperwork reasons alone (missing/
|       late report, an absent pinned field, or a declared-vs-executed
|       shortfall from an invalid scalar) is a fix-round item, not
|       Branch 6.
|
`-- BRANCH 7 — ALL VERIFIED NEGATIVE (readings hits 0, no
    acceptance-relevant gate pass, G08 gate passes 0, G06 confirms or
    refutes odd dominance without any decodable reading, G05 either
    verdict, controls pass, G10 guard PASS + census COMPLETE)
    `-- The parity branch is exhausted at its pre-registered level:
        record in dead_ends.md (append-only) that the odd-row stream
        (128) and even-row stream (128), their Bifid readings, the
        census cells and parity key material yield no decodable
        reading under any primary-supported form tested in Batches
        001-007, joining the closed nested structure (columns {4,9} /
        classes {B,D} / residues {25,22} mod 32, {54} mod 64). Batch
        008 then follows the 076 Branch 6 route: a fresh A01-style
        primary census to identify the next primary-supported
        programme, with the SHA operand and the 91/472/479
        interpretation still open per 072 CONTINUE §B. A09-style
        controls, the oracle guard, and the verified oracle carry over
        unchanged; oracle_verified remains the ONLY permitted
        derivation path.
```

## Standing constraints for Batch 008

- Do not repeat: all Batch 001–006 families at their enumerated
  parameters (see 078 CONTINUE), and now G01's stream statistics at
  seed 20261201, G02's/G03's 4 streams each, G04's 32 Bifid outputs,
  G05's bag tests at α = 0.0125, G06's row LOO at its family alphas,
  G07's 6 sets, and G08's 144 attempts — whatever CI returns, the
  pre-registration is the scope; no re-cutting, no new groupings of
  the same positions without new primary evidence.
- Row conventions (079 REPORT §3): parity **streams** count rows
  within the object (after_Z odd 99 / even 112); **row LOO** on
  after_Z uses original row indices. Any Batch 008 cut must state its
  convention in its PROTOCOL before any run.
- Degenerate units of ≤2 positions are never standalone evidence
  (079 standing rule, from 078's F01/F03 experience).
- The mod-128 residue ladder stays closed; there is no mod-256 level.
- TAIL source offsets are never reset; diagnostic cuts are controls,
  not instructions. The 16-column representation is exploratory in
  origin — its p-values are local evidence, never to be multiplied
  across nested cuts or null models.
- SciPy, base58 and coincurve are NOT CI dependencies: probes copy
  `table`/`prepare`/`score` verbatim (or guard imports) and build
  inputs stdlib-only (the D02/D03 pattern).
- A batch is promoted in the register only on a CI-verified promising
  discovery (program §5). Batches 001–003 and 005 are not promoted;
  Batch 004 was promoted on its CI-verified localisation; Batch 006's
  promotion is assessed only via its Branch 1 / re-verified Branch 2;
  Batch 007 likewise.
