# Continuation tree — Batch 006 (from Batch 005 / Experiment 077)

**NOT SOLVED.** Batch 005 tested whether the letters at the CI-localised
positions (columns {4,9} × selector classes {B,D} in even256) form a
decodable subsequence: direct, Bifid, order, column-pair and
class-restricted readings, restricted subsequences as AES key material,
second-order statistics on the restricted sets, and planted controls.
Every branch below is conditional on the Batch 005 CI run. Read the
CI-produced `results/*.json` first — do not branch on pre-CI claims,
including the expectations recorded in REPORT §1/§2.

```text
BATCH 005 CI (repo tests + oracle guard set + 077 probes, E10 census in Phase 2)
|
|-- BRANCH 1 — PRIZE HIT (any exact target match in E02 / E03 / E04-trigger /
|   E05 / E06 hits[])
|   `-- STOP all new families. Batch 006 = verification only:
|       re-derive the hit material in a fresh CI job via 074 oracle_verified,
|       confirm the producing probe's controls in the same report, confirm
|       E10 census counts. Record ONLY the fact of match + derivation form +
|       address + serialization. This is the acceptance gate; Batch 005 is
|       promoted per program §5.
|
|-- BRANCH 2 — GATE-PASSING PLAINTEXT WITHOUT A PRIZE HIT (an E06 stream-B
|   reading passes the verbatim gate, or an E07 attempt is padding-valid AND
|   passes the C04 gate, or E04 records an exact primary-word match whose
|   reading extends to a sustained plaintext)
|   |-- Treat the plaintext as a candidate NEW INSTRUCTION, not a solution:
|   |   Batch 006 first re-verifies it (fresh CI re-run, controls incl.
|   |   E09's planted pipeline control and the producing probe's controls,
|   |   inverse/planted confirmation of the exact rule).
|   |-- If re-verified: follow the plaintext's own instruction with a
|   |   pre-registered 10-agent batch; the producing rule becomes a
|   |   confirmed decoding step and Batch 005 is assessed for promotion.
|   `-- If it does not re-verify: record as a gate artefact in
|       dead_ends.md with the failing control named; proceed to Branch 5.
|
|-- BRANCH 3 — E08 RESIDUAL SIGNAL (any of the 6 restricted cases at
|   p < 0.008333, with E08's shuffled calibration control clean)
|   |-- The restriction does NOT fully explain the order signal: the
|   |   residual lives inside the restricted set. Batch 006 restricts
|   |   further ONLY along E08's own CI-produced deeper localisation
|   |   (sub-column residues mod 32 / mod 64 named in E08's report) —
|   |   a Batch-005-style restricted-decoder batch on that smaller set,
|   |   same disciplines (primary-supported readings only, planted
|   |   controls first, oracle_verified only). No other new cuts: the
|   |   pre-registration is the scope.
|   `-- If E08's deeper LOO names no sub-column (residual present but
|       diffuse within the restricted set): record that in dead_ends.md
|       and proceed to Branch 5 — do NOT scan further groupings.
|
|-- BRANCH 4 — CONTROL / INTEGRITY FAILURE (E01 reproduction or length
|   assertion exits 1; E02/E03/E06 control failure; E07 phase2 or planted
|   control failure; E09 any assertion fails; E10 guard FAILs)
|   |-- The affected family's result is INCONCLUSIVE, not negative:
|   |   E01 failure invalidates every 077 extraction until fixed; E09
|   |   failure invalidates the E01/E02 pipeline verdict; E07 control
|   |   failure voids all 504 attempts; an E10 guard FAIL freezes all
|   |   077 negatives that relied on the offending probe.
|   |-- Batch 006 first repairs the method and re-runs exactly that
|   |   family in CI — nothing else new until it returns a
|   |   control-passing verdict.
|   `-- E10 census INCOMPLETE for paperwork reasons alone (missing/late
|       report, an absent pinned field, or a declared-vs-executed
|       shortfall from an invalid scalar — see REPORT §3) is a
|       fix-round item, not Branch 4.
|
`-- BRANCH 5 — ALL VERIFIED NEGATIVE, NO RESIDUAL (all hits 0, no
    acceptance-relevant gate pass, E08 reports no residual case —
    "restriction fully explains the signal at this statistic" —
    controls pass, E10 guard PASS + census COMPLETE)
    `-- The restricted-decoder branch is closed at the localised sets:
        record in dead_ends.md (append-only) that columns {4,9} ×
        classes {B,D} carry the order signal statistically but yield
        no decodable reading under any primary-supported form tested
        in Batches 001–005, and that the restriction exhausts the
        signal (E08). Batch 006 then follows the 076 Branch 6 route:
        a fresh A01-style primary census to identify the next
        primary-supported programme, with the SHA operand and the
        91/472/479 interpretation still open per 072 CONTINUE §B.
        A09/B10/C09/C10/D09/D10/E09/E10-style controls, the oracle
        guard, and the verified oracle carry over unchanged;
        oracle_verified remains the ONLY permitted derivation path.
```

## Standing constraints for Batch 006

- Do not repeat: Batch 001 families (verified negative), B07's 8 rules and
  B08's 42 ops (closed, Dead End #47), C04's 392-combination frame, C05's
  640-output frame, C06's excluded combinations, the digit-stream/final-blob
  branch (closed, Dead End #48), D02–D04's statistics at their enumerated
  objects/spans/columns, D06's 8 relation families, D08's 6 combinations,
  and now E02's 28 streams, E03's 112 Bifid outputs, E05's 8 streams,
  E06's 4 streams, and E07's 504 attempts at their enumerated parameters —
  whatever CI returns, the pre-registration is the scope; no re-cutting,
  no new groupings of the same positions without new primary evidence.
- The wrong-stream question is CLOSED: [195:765] is the stream.
- TAIL source offsets are never reset; diagnostic cuts are controls, not
  instructions. The 16-column representation is exploratory in origin —
  its p-values are local evidence, never to be multiplied across nested
  cuts or null models. E08's mod-32/64 step is permitted ONLY because it
  was pre-registered inside 077's PROTOCOL as the single deeper level.
- SciPy, base58 and coincurve are NOT CI dependencies: any future probe
  that needs the 072 statistic copies `table`/`prepare`/`score` verbatim
  (or guards the import), and any future input construction is stdlib-only
  (the D02/D03 pattern). Importing 072's `order_audit.py` or 070's
  `probe.py` unguarded will fail in CI.
- A batch is promoted in the register only on a CI-verified promising
  discovery (program §5). Batches 001–003 are not promoted; Batch 004
  was promoted on its CI-verified localisation; Batch 005 is promoted
  only via Branch 1 or a re-verified Branch 2.
