# Continuation tree — Batch 003 (from Batch 002 / Experiment 074)

**NOT SOLVED.** Batch 002 was an integrity batch: settle the oracle, recheck
Batch 001 with a verified oracle, open the prime-basics programme, fix the
SalPhaseIon slice. Every branch below is conditional on the Batch 002 CI run.
Read the CI-produced `results/*.json` first — do not branch on pre-CI claims,
including the Priority-0 leaning in REPORT §2.

```text
BATCH 002 CI (repo tests + fixed A10 + 074 probes, B10 census last)
|
|-- BRANCH 1 — RECHECK HIT (any of B03–B06 reports an exact prize match)
|   `-- STOP all new families. Batch 003 = verification only:
|       re-derive the hit material in a fresh CI job with BOTH oracle
|       implementations (cryptography + stdlib cross-check), confirm the
|       positive controls in the same report, confirm B10 census counts.
|       Record ONLY the fact of match + derivation form + address +
|       serialization. This is the acceptance gate; the batch that
|       produced the hit is promoted per program §5.
|
|-- BRANCH 2 — ORACLE WAS BUGGY (B01 verdict: X/Y pubkeys disagree, or the
|   stdlib side disagrees with the library AND the 2G/3G constants)
|   |-- Batch 001 negatives that B03–B06 rechecked with the verified
|   |   oracle are settled by those recheck reports (read them first).
|   |-- Any Batch 001 family NOT covered by a matching-count recheck
|   |   remains provisional: Batch 003 re-runs exactly those families
|   |   with oracle_verified, nothing else new.
|   |-- Fix or retire the defective stdlib code wherever it still lives
|   |   (073 probes' local copies) so no future batch can import it
|   |   silently; A10 stays in the per-push CI run until green.
|   `-- Only after every family is verified-negative: proceed to
|       Branch 4's programme with the verified oracle mandatory.
|
|-- BRANCH 3 — VECTOR WAS WRONG (B01 verdict: X/Y/Z agree with each other
|   and with the 2G/3G constants; the claimed k=2 address matches a
|   different tested scalar or none)  [the pre-CI leaning]
|   |-- Batch 001's derivation was correct; B03–B06 rechecks convert the
|   |   negatives to VERIFIED negatives for every family whose counts
|   |   match (B10 census COMPLETE is the certificate).
|   |-- Record the corrected k=2 vector provenance in discoveries.md /
|   |   evidence.md at batch close (root docs, same push, CI-verified
|   |   statements only).
|   |-- Drop the non-A10 073 probes from per-push CI (workflow_dispatch
|   |   only); A10 may also be retired once green in two consecutive runs.
|   `-- Batch 003 proceeds to Branch 4's programme directly.
|
`-- BRANCH 4 — ALL VERIFIED NEGATIVE (no hit anywhere in B03–B08;
    census COMPLETE; B09 regression green)
    `-- Batch 003 — deepen the only primary-supported programme, now on a
        trusted oracle (10 agents, pre-registered, CI-only):
        |-- Prime-basics, second order: if B07/B08 produced any near-
        |   structure (yin-yang observable pass, non-random score), deepen
        |   ONLY that rule with neighbouring primary parameters + inverse
        |   confirmation; otherwise treat reinsertion/zeroing as closed
        |   at the enumerated sets and say so in dead_ends.md.
        |-- SalPhaseIon digit streams: with the slice now fixed, re-run
        |   the analyses that consumed the WRONG [194:764] stream and
        |   record which earlier conclusions change (byte-level diff of
        |   affected derived outputs vs their pre-fix versions).
        |-- The two SalPhaseIon digit streams' byte-for-byte relationship
        |   to the final encrypted blobs (072's strongest unresolved
        |   branch) — new families must cite primary evidence first,
        |   per A01's census discipline.
        `-- A09/B10-style controls and the verified oracle carry over
            unchanged; oracle_verified becomes the ONLY permitted
            derivation path (no new local EC implementations).
```

## Standing constraints for Batch 003

- Do not repeat: Batch 001's declared families (now rechecked), Batch 002's
  B07 8 rules and B08 42 operations at their enumerated parameters, the 072
  prime bit-selection family, the 070 static bit-map census, the 071
  literal/bridge/source families, fitted offsets/masks/HD paths without
  new primary evidence.
- TAIL source offsets are never reset; diagnostic cuts are controls, not
  instructions.
- The verified oracle (`oracle_verified.py`, 074) is the single derivation
  path from Batch 003 onward; any new probe that implements its own EC
  math fails review.
- A batch is promoted in the register only on a CI-verified promising
  discovery (program §5). Neither Batch 001 nor Batch 002 is promoted on
  pre-CI evidence.
