# Continuation tree — Batch 007 (from Batch 006 / Experiment 078)

**NOT SOLVED.** Batch 006 verified E08's deeper units under a fresh seed
(F01), censused the full column × row-parity grid (F02) and the
class × parity / three-way grids (F03), and ran readings on the union
set (F05), residue-ordered extractions (F06), union/residue key
material (F07), third-order statistics (F08), with planted controls
(F09) and the oracle guard + census (F10). Every branch below is
conditional on the Batch 006 CI run. Read the CI-produced
`results/*.json` first — do not branch on pre-CI claims, including the
expectations recorded in REPORT §1/§2. Apply F01's retirement rule
first: any unit F01 marks NOT CONFIRMED is retired, and readings
attributable to it (F06 groups G22→U2, G25→U3/U1, G54→U4; the residue
subsequences in F07) are discounted before any branch is evaluated.

```text
BATCH 006 CI (repo tests + oracle guard set + 078 probes, F10 census in Phase 2)
|
|-- BRANCH 1 — PRIZE HIT (any exact target match in F05 / F06 hits[])
|   `-- STOP all new families. Batch 007 = verification only:
|       re-derive the hit material in a fresh CI job via 074
|       oracle_verified, confirm the producing probe's controls in the
|       same report, confirm F10 census counts. Record ONLY the fact of
|       match + derivation form + address + serialization. This is the
|       acceptance gate; Batch 006 is promoted per program §5.
|
|-- BRANCH 2 — GATE-PASSING PLAINTEXT WITHOUT A PRIZE HIT (an F05
|   full256 union reading passes the verbatim gate, or an F07 attempt
|   is padding-valid AND passes the C04 gate)
|   |-- Treat the plaintext as a candidate NEW INSTRUCTION, not a
|   |   solution: Batch 007 first re-verifies it (fresh CI re-run,
|   |   controls incl. F09's planted machinery control and the
|   |   producing probe's controls, inverse/planted confirmation of
|   |   the exact rule).
|   |-- If re-verified: follow the plaintext's own instruction with a
|   |   pre-registered 10-agent batch; the producing rule becomes a
|   |   confirmed decoding step and Batch 006 is assessed for promotion.
|   `-- If it does not re-verify: record as a gate artefact in
|       dead_ends.md with the failing control named; proceed to the
|       applicable branch below.
|
|-- BRANCH 3 — F01 RETIRES UNITS (any of U1–U4 NOT CONFIRMED, with
|   F01's reproduction control passing)
|   |-- A retired unit leaves every later set: Batch 007 sets are
|   |   rebuilt without it (union residues, F06-style groups, key
|   |   material), and the retirement is recorded in dead_ends.md as a
|   |   fresh-seed non-replication at the stated threshold.
|   |-- If SOME units survive: Batch 007 continues on the surviving
|   |   units only, under the applicable branch below (4/5/7), with the
|   |   surviving set as the new restriction — no re-scan of retired
|   |   groupings.
|   `-- If ALL FOUR units are NOT CONFIRMED: E08's deeper localisation
|       does not replicate under a fresh seed — record it in
|       dead_ends.md as a fragile second-order artefact (2–4 positions
|       per unit), the parity/residue branch CLOSES, and Batch 007
|       follows Branch 7's fresh primary census.
|
|-- BRANCH 4 — NEW SIGNAL-CARRYING CELLS (F02 or F03 reports a cell
|   below its family alpha that is NOT implied by the known structure
|   — known: column 9 odd rows, column 6 parity cells behind residues
|   22/54, classes B/D and their three-way cells in columns {4,6,9})
|   `-- Batch 007 = a restricted-decoder batch on exactly the new
|       CI-named cells (primary-supported readings only, planted
|       controls first, oracle_verified only), same disciplines as
|       Batches 005–006. No other new cuts: the census output is the
|       pre-registration. Cells already covered by Batch 005/006
|       readings at their enumerated parameters are not re-read.
|
|-- BRANCH 5 — F08 RESIDUAL ON THE UNION (any union case p < 0.025,
|   calibration clean)
|   `-- Batch 007 restricts one further level ONLY along the mod-128
|       units F08's own report names (restricted readings + statistics
|       on that set). This is the LAST pre-registered deeper level
|       (077 CONTINUE standing constraint): if F08's deeper step names
|       no unit, or Batch 007's level produces no confirmed structure,
|       the nested branch closes in dead_ends.md — do NOT descend to
|       mod 256 or scan further groupings.
|
|-- BRANCH 6 — CONTROL / INTEGRITY FAILURE (F01 reproduction or
|   calibration exits 1 — verdicts VOID; F04 assertion failure; F05/
|   F06 control failure; F07 control exit 1 — all 288 attempts void;
|   F09 any assertion fails — F02/F03 verdicts inconclusive; F10 guard
|   FAIL)
|   |-- The affected family's result is INCONCLUSIVE, not negative.
|   |   Batch 007 first repairs the method and re-runs exactly that
|   |   family in CI — nothing else new until it returns a
|   |   control-passing verdict.
|   `-- F10 census INCOMPLETE for paperwork reasons alone (missing/
|       late report, an absent pinned field, or a declared-vs-executed
|       shortfall from an invalid scalar — see REPORT §3) is a
|       fix-round item, not Branch 6.
|
`-- BRANCH 7 — ALL VERIFIED NEGATIVE (F01 confirms the units it
    confirms, but F05/F06 hits 0, no acceptance-relevant gate pass,
    F08 reports no residual — "union restriction explains the signal
    at this statistic" — F02/F03 cells reduce to the known structure,
    controls pass, F10 guard PASS + census COMPLETE)
    `-- The parity/residue branch is exhausted at every pre-registered
        level: record in dead_ends.md (append-only) that the nested
        structure columns {4,9} / classes {B,D} / residues {25,22}
        mod 32, {54} mod 64 carries the order signal statistically but
        yields no decodable reading under any primary-supported form
        tested in Batches 001–006. Batch 007 then follows the 076
        Branch 6 route: a fresh A01-style primary census to identify
        the next primary-supported programme, with the SHA operand and
        the 91/472/479 interpretation still open per 072 CONTINUE §B.
        A09/B10/C09/C10/D09/D10/E09/E10/F09/F10-style controls, the
        oracle guard, and the verified oracle carry over unchanged;
        oracle_verified remains the ONLY permitted derivation path.
```

## Standing constraints for Batch 007

- Do not repeat: Batch 001 families (verified negative), B07's 8 rules
  and B08's 42 ops (closed, Dead End #47), C04's 392-combination frame,
  C05's 640-output frame, C06's excluded combinations, the
  digit-stream/final-blob branch (closed, Dead End #48), D02–D04's
  statistics at their enumerated objects/spans/columns, D06's 8
  relation families, D08's 6 combinations, E02's 28 streams, E03's 112
  Bifid outputs, E05's 8 streams, E06's 4 streams, E07's 504 attempts,
  and now F01's unit verification at seed 20261130 / 20,000 perms,
  F02's 64-cell grid, F03's 16 + 48 cells, F05's 20 union readings,
  F06's 10 streams + 4 digraph forms, and F07's 288 attempts at their
  enumerated parameters — whatever CI returns, the pre-registration is
  the scope; no re-cutting, no new groupings of the same positions
  without new primary evidence.
- The union definition is settled (078 REPORT §3): residue terms are
  class-restricted (sub-columns of the classes-only set); the union
  equals cols {4,9} ∪ classes {B,D} as a set (135 / 110 positions).
  Do not re-open the unrestricted-residue reading.
- The wrong-stream question is CLOSED: [195:765] is the stream.
- TAIL source offsets are never reset; diagnostic cuts are controls,
  not instructions. The 16-column representation is exploratory in
  origin — its p-values are local evidence, never to be multiplied
  across nested cuts or null models. The mod-128 step in F08 is
  permitted ONLY because it was pre-registered in 077/078; Branch 5
  above is its single permitted continuation, and there is no
  mod-256 level.
- SciPy, base58 and coincurve are NOT CI dependencies: any future
  probe that needs the 072 statistic copies `table`/`prepare`/`score`
  verbatim (or guards the import), and any future input construction
  is stdlib-only (the D02/D03 pattern). Importing 072's
  `order_audit.py` or 070's `probe.py` unguarded will fail in CI.
- A batch is promoted in the register only on a CI-verified promising
  discovery (program §5). Batches 001–003 are not promoted; Batch 004
  was promoted on its CI-verified localisation; Batch 005 was not
  promoted (localisation routed this batch; no plaintext, no hit);
  Batch 006 is promoted only via Branch 1 or a re-verified Branch 2.
