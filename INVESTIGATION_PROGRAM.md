# GSMG 5 BTC Puzzle — Investigation Program (from 2026-11-29)

Owner order (2026-11-29): clone `turjaun985123/gsmgiopuzzle`, do not stop until
the puzzle is solved, assign **10 agents per batch**, do **not** call a batch a
"wave" until it produces a **promising discovery**, do **no local tests** —
all verification via **GitHub Actions CI only** — and keep **all data very
organized, professionally**.

## 1. Status at program start

- **Puzzle: NOT SOLVED.** No private key / prize mechanism independently established.
- Latest verified snapshot: experiment **072** (2026-10-14).
- Prize targets (both must be checked, both serializations — compressed + uncompressed):
  - `1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe` (~1.256 BTC at last recorded observation)
  - `17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa` (~3.7505 BTC at last recorded observation)
- Acceptance gate (only this counts as solved): a candidate material that
  derives **exactly** one target address, OR sustained structured plaintext
  through a primary-supported decoding rule with a planted/inverse control.
  A readable word, valid padding, valid WIF, matching length, or a hash match
  alone is **not** proof.

## 2. Operating rules

| Rule | Detail |
|---|---|
| Batch size | Exactly 10 agents per batch, reported as actual count |
| Naming | "Batch NNN" only. "Wave" is reserved and may be used only after a promising discovery is verified in CI |
| Testing | **No local test runs.** Agents write code/reports; verification runs only in GitHub Actions CI |
| Push discipline | One consolidated push per batch, then one consolidated CI-fix round if needed |
| Evidence | `raw/` is immutable. Every derived output names its parent artifact hashes |
| Secrets | Candidate materials stay offline in reports as hashes/counts unless an exact prize match is found; no external submission, signing, or broadcasting |
| Organization | Every batch lives in its own experiment folder (see §4); root indexes are updated in the same push |

## 3. Confirmed foundation (do not re-prove, do not repeat)

- Phase 1 grid → `theseedisplanted` — VERIFIED
- Phase 2 AES-256-CBC, password `sha256("causality")` hex, `-md sha256` — VERIFIED
- Bifid (LEAD square, full period, TAIL570) → `BTCSEED` + reversed-even `SHAKMODEST` — CONFIRMED, unique header key among 362,880 orders
- Split: `BTCSEED7 | block91 ending sole Z | suffix472`; header+suffix = 479 = canonical yellow-prime sum; Architect `PRIVATEKEY` at offset 479, offset 472 begins `TAKETHEPRIVATEKEY` — CONFIRMED lengths, FITTED pointer
- Suffix inverse = `TAIL[49:285] + TAIL[334:570]` — EXACT source spans
- even256 = even285 rail minus I/O, with aligned odd B/C/D/E selector — CONFIRMED object
- Residual 16-column order signal persists after SHA-prefix removal, after whole prefix through Z, and under selector-preserving shuffles; after-Z conditional row p≈0.00065 — LOCAL STRUCTURAL EVIDENCE

**Do-not-repeat list (from 072 CONTINUE):** 6,912 prime bit-selection paths (5,328 materials); raw static bit-map census in 070; literal/bridge/source families in 071; fitted offsets / extra masks / cipher catalogues / HD paths without new primary evidence.

## 4. Professional organization

```text
experiments/073-positional-decoder-2026-11-29/   <- Batch 001 experiment
  README.md          batch identity, status, index of everything in the folder
  PROTOCOL.md        exact hypotheses, parameters, acceptance gates (pre-registered)
  BATCH_LOG.md       chronological log: agents, assignments, returns, decisions
  agents/            A01.md … A10.md — one file per agent: assignment + findings
  hypotheses/        H01.md … — one file per hypothesis, linked to agent + script
  scripts/           probe scripts for this batch (run only in CI)
  results/           CI-produced JSON reports (committed from CI artifacts / rerun refs)
  REPORT.md          batch report (written at batch close)
  CONTINUE.md        route tree for the next batch (written at batch close)
  SNAPSHOT_SHA256.json  file bindings, following 069–072 convention
INVESTIGATION_PROGRAM.md   this file — program rules + batch register (§5)
```

Root files `README.md`, `FINAL_SOLUTION.md`, `discoveries.md`, `dead_ends.md`,
`evidence.md` are updated **only** at batch close, in the same push, and only
with CI-verified statements.

## 5. Batch register

| Batch | Experiment | Focus | Agents | CI | Result |
|---|---|---|---|---|---|
| 001 | 073-positional-decoder-2026-11-29 | Primary-supported positional decoder on even256 / paired source, using exact TAIL source spans and residual order signal | 10 | run 46272963883: tests PASS, all 9 probes ran, hits=0; A10 k=2 oracle vector FAIL (integrity item) | closed — all negative (oracle cross-check settled in Batch 002 — negatives VERIFIED); NOT a wave |
| 002 | 074-oracle-recheck-2026-11-29 | Oracle cross-check (Priority-0) + verified recheck of all Batch 001 families + prime-basics reinsertion | 10 | runs 46279662103 + 46279764748 SUCCESS: Priority-0 settled (vector defective, derivation correct); rechecks all hits=0; census COMPLETE | closed — Batch 001 negatives VERIFIED; NOT a wave |

A batch is promoted to a "wave" in this register only when its REPORT.md
records a promising discovery verified in CI (exact gate progress, a new
confirmed decoding step, or a uniquely-selecting structural result that
survives its pre-registered controls).

## 6. Batch 001 — priority question

From 072 CONTINUE, Priority 1 [A]: *derive a primary-supported positional
decoder.* The paired source is explicit: inverse Bifid of the decoded suffix
gives `TAIL[49:285] + TAIL[334:570]`; those spans must keep their source
offsets. Before proposing a decoding rule, an agent must state how it uses
source position and why its key, index base, and period follow from primary
instructions. Indices are **not** reset after diagnostic cuts.
| 003 | 075-digitstream-blobs-2026-11-29 | Wrong-stream rerun + digit-stream/final-blob branch + prime-basics closure | 10 | runs 46280426604-46280774435, final SUCCESS: all verified negative, census COMPLETE, guard PASS | closed — Branch 4; NOT a wave |
| 004 | 076-order-signal-2026-11-29 | even256 order-signal localisation + LEAD91↔TAIL570 + Chain-4/Cosmic logic | 10 | runs 46281879181 (fail, 3 probe defects) → 46352374387 SUCCESS: localisation CI-verified — columns 4/9, classes B/D; refined p 0.0007–0.0009; census COMPLETE | **PROMISING DISCOVERY — promoted (first wave)** |
| 005 | 077-restricted-decoder-2026-11-30 | Decoder restricted to columns {4,9} x classes {B,D} | 10 | runs 46357801565 + 46358969878 SUCCESS: all readings hits 0/gates 0 (232+480+44+80 comparisons, 504 key attempts); E08 residual in classes-only localised deeper — mod-32 residues 25/22, mod-64 residue 54; census COMPLETE | closed all-verified; deeper localisation routes Batch 006 |
| 006 | 078-parity-residues-2026-11-30 | Deeper residues + row-parity census + union readings | 10 | run 46361671571 FAILURE (F01 criterion flaw, fixed same round): U1/U2 CONFIRMED, U3/U4 unverifiable; F02 col9 x odd rows both objects; F03 all carrying cells odd-row (D x odd = 25 pos, delta 37.5); readings hits 0 | closed pending fix-run verdict; routes Batch 007 |
| 007 | 079-odd-row-stream-2026-11-30 | Odd-row stream readings/bags/row LOO | 10 | run 46362634775 FAILURE (G09 P2); re-run verdicts from Batch 008: odd-row framing NOT supported (H05 contrast), cell readings/key material hits 0 under valid controls (H06/H07) | CLOSED (via Batch 008 re-runs) |
| 008 | 080-controls-repair-2026-12-02 | Branch 6 repair: plants, instruments, gated re-runs | 10 | runs 46833052026 (H09 SyntaxError) + 47633418820 (fix round): H01 PLANT_DESIGN_DEFECT confirmed; row instruments VALIDATED (H02/H09 plant-C); cell census NOT VALIDATED (transplant Δ30.96→10.66) → F02/F03 cell flags downgraded; H04 shape NONE; H10 guard PASS | CLOSED — instrument map established |
| 009 | 081-order-as-carrier-2026-12-06 | The permutation itself as carrier: Lehmer code, rank stream, inversion vector | 10 | pending | written, awaiting CI — 10/10 agents; J05 exact restriction test + J06 LEAD91/suffix472 signal test are the structural candidates; literal planted-word design proved infeasible by J02/J03/J09 and amended pre-run (greedy/plantable/feasible forms) |
