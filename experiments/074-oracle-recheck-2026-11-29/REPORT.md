# Report — Batch 002 / Experiment 074: Oracle Cross-Check + Verified Recheck

Date: 2026-11-29 · Status: **WRITTEN, AWAITING CI** · Puzzle: **NOT SOLVED**
Agents: **10 / 10 actually ran** (B01–B10, parallel batch) · Local execution: **none** (all probes are CI-only) · This batch is **not** called a wave (see §4).

## 1. Per-agent summary

| Agent | Assignment | Probe script(s) | Declared scope | One-line finding (pre-CI) |
|---|---|---|---|---|
| B01 | Priority-0 oracle cross-check (X stdlib vs Y `cryptography` vs Z repo, pubkey-byte level) | `scripts/b01_oracle_crosscheck.py` | Scalars k=1..10, 2^128+1, sha256("causality"); 4 embedded vectors | Static audit predicts the **embedded k=2 expected address is the defective side**, not the stdlib code — see §2 (UNVERIFIED). Probe also diagnoses which tested scalar, if any, actually derives the claimed address. Exit 1 only if X/Y pubkeys disagree. |
| B02 | Verified shared oracle + A10 fix | `scripts/oracle_verified.py`, `scripts/b02_oracle_verified_probe.py`; edited 073 `a10_oracle_audit.py` | k=1 vectors + 2G/3G x-constants; agreement sweep k=1..10 | Oracle derives via `cryptography` SECP256K1, pins k=2 to the published 2G x-coordinate (disputed address asserted nowhere), cross-checks A10 stdlib byte-for-byte. A10 edited minimally (4 changes): derivation delegates to the oracle, k=2 address assertion replaced by the pubkey-x vector, derived k=2 address kept as data only. |
| B03 | Recheck A02 columnar + A03 routes | `scripts/b03_recheck_a02_a03.py` | A02: 120 materials / 480 comparisons; A03: 44 materials (28 unique) / 176 comparisons | Byte-identical regeneration copied from 073; checks only via verified oracle (confirmed real API `address_from_scalar`); material-set hashes + fidelity booleans vs committed 073 CI JSONs. |
| B04 | Recheck A04 selector-shift | `scripts/b04_recheck_a04.py` | 66 variants → 132 materials → 528 derivations; plaintext gate re-evaluated | Generation copied without redesign (V001–V066); oracle imported defensively with a documented `cryptography` fallback; the 073 stdlib derivation is never used for checking. |
| B05 | Recheck A05 bifid2 + A06 numeric | `scripts/b05_recheck_a05_a06.py` | A05: 96 materials / 192 addresses, round-trip 24/24; A06: 70 materials → 210 keys → 420 addresses → 840 comparisons | **A06 discrepancy reconciled:** 420 = addresses (210 keys × 2 serializations), 840 = comparisons (420 × 2 targets) — both 073 figures are correct on different bases. Hit records carry form + address + serialization only (073 A06's embedded `key_hex` practice dropped). |
| B06 | Recheck A07 digitstreams + A08 half-split | `scripts/b06_recheck_a07_a08.py` | A07: 12 materials / 48 checks; A08: 54 materials / 216 checks; total 66 / 264 | **A08 discrepancy reconciled:** pre-CI "≤92" was the un-deduped bound (46×2); dedup gives 46 labelled → 45 distinct streams (one collision) → 54 materials, matching the 073 CI JSON. Regenerated material-hash sets are compared against the committed 073 CI JSONs, aborting loudly on mismatch. |
| B07 | Prime-basics reinsertion I | `scripts/b07_prime_reinsertion.py` | 3 families / 8 rules / 16 materials / 48 scalars | Honestly small primary-supported set only: R1 restore removed blocks' {b,c,e,g} symbols at original TAIL offsets; R2 insert `bceg` block at gap junction/start/end; R3 insert each basic at its numeric position (labelled an interpretation; its falsified Genesis analogue disclosed). Spans `TAIL[49:285]+TAIL[334:570]`, offsets never reset. |
| B08 | Prime-basics reinsertion II (zeroing + yin-yang) | `scripts/b08_zeroing_yinyang.py` | 42 enumerated ops; 12 vacuous by construction; 30 testable, ≤60 materials | The hints contain exactly **one** zeroing sentence (2021-12-25) with no criterion; the only non-invented sets are the prime-basic value/position readings and 069's poster-balance sets {5} and {2,3}. Position-based zeroing is provably vacuous on the TAIL spans. Yin-yang observable pre-registered (≥1 zeroed char, even length, equal A1Z26 half-sums) before testing. |
| B09 | `analyze_salphaseion.py` slice fix | edited repo-root `scripts/analyze_salphaseion.py`; `scripts/b09_salphaseion_slice_regression.py` | 1-line fix + regression probe | Slice changed `[194:764]` → `[195:765]` with an authority comment (registry → A07 re-derivation → CI run 46272963883). The regression probe extracts the slice literal from the source file itself and binds it to the CI-confirmed LEAD91/TAIL570 hashes — a future regression fails CI. Note: the old slice is also 570 long; length alone could never catch it. |
| B10 | Controls + completeness census | `scripts/b10_controls_census.py` | Controls for both rule types; census over B03–B06 reports | Planted/inverse controls on a synthetic 570-char analogue at the exact registry spans (incl. negative controls: span-reset offsets fail; off-by-one fails). Census verdict is COMPLETE only if all four recheck reports are present with matching counts; missing reports are recorded as MISSING, never a crash. Census checks A06 against the CI basis (420 addresses) and flags the 840-comparisons basis explicitly. |

## 2. Priority-0 verdict prediction (UNVERIFIED until CI)

**Leaning: the embedded expected k=2 address in A10's vector set is wrong; the Batch 001 stdlib derivation is very likely correct.**

Reasoning (B01's static audit, corroborated by B02's design):
1. k=1 passing in both serializations fully exercises the hash160 + Base58Check pipeline but exercises **no point arithmetic at all** (1·G = G), so k=1 success neither convicts nor clears the EC math — the EC code had to be audited formula by formula.
2. That audit of `pt_add`/`scalar_mult` (doubling slope, addition slope, result formulae, LSB-first double-and-add), hand-walked for k=2 and k=3, found **no defect in any path k=2 executes**.
3. The mismatch shape is consistent with a mislabelled vector: the produced `1cMh228HTCiwS8ZsaakH8A8wze1JR5ZsP` vs claimed `1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb` — B01's probe contains an in-set diagnostic that identifies which tested scalar (if any) derives the claimed address, settling this without relying on recollection.
4. Independent anchor: the published 2G x-coordinate `c6047f…709ee5` is not in dispute; B01/B02 both pin k=2 at the **pubkey-byte level**, isolating EC math from hash/Base58 entirely.

Latent defects B01 recorded for honesty (none reachable by the k=2 walk or the tested scalars): `pt_add` lacks the P + (−P) inverse case, doubling a y=0 point shares the `inv(0)` flaw, `b58check` pads from payload (harmless for 0x00-version P2PKH), `scalar_mult` does not reduce mod N.

**Consequence if CI confirms the leaning:** Batch 001's negatives stand as correct (and B03–B06 convert them to *verified* negatives in this same run). If CI instead shows X/Y pubkey disagreement, every Batch 001 negative stays provisional and Batch 003 becomes an oracle-repair + full-recheck batch (see CONTINUE.md).

## 3. Recheck count table (Batch 001 declared vs Batch 002 recheck target)

| Family | Batch 001 declared (073 REPORT §1) | Batch 001 CI basis (073 verdict table / CI JSONs) | Batch 002 recheck | Agent |
|---|---|---|---|---|
| A02 columnar | 120 materials / 480 comparisons | 120 / 480 | 120 / 480 | B03 |
| A03 routes | 44 materials / 176 comparisons | 44 (28 unique) / 176 | 44 (28 unique) / 176 | B03 |
| A04 selector-shift | 132 materials / 528 derivations | 132 / 528, 0 gate passes | 132 / 528 + gate re-evaluated | B04 |
| A05 bifid2 | 96 materials / 192 addresses | 96 / 192, round-trip 24/24 | 96 / 192, round-trip re-asserted | B05 |
| A06 numeric | 70 materials / 210 keys / **840 comparisons** | **420 addresses** | 70 / 210 keys / 420 addresses / 840 comparisons (bases reconciled) | B05 |
| A07 digitstreams | 12 materials / 48 checks | 12 / 48 | 12 / 48 | B06 |
| A08 half-split | 46 labelled ops / ≤92 materials | **54 materials** | 54 materials / 216 checks (dedup reconciled) | B06 |
| **Total rechecked** | — | **528 materials** (B10 census basis) | **528 materials** | B10 census |

New families this batch (not rechecks): B07 — 16 materials / 48 scalars; B08 — ≤60 materials from 30 non-vacuous ops. B09 — code fix + regression probe, no candidates. B01/B02/B10 — oracle/controls/census, no candidates.

Coordinator inspection notes: all recheck probes bind to the real `oracle_verified` API (`address_from_scalar`, `privkey_to_address`, `key_bytes_to_address`, `address_from_material` all exist in the module); `oracle_verified.py` itself has a `__main__` self-check (exit 0/1), so the CI glob running it directly is safe and useful. B10's census is order-sensitive — see the CI recommendation in §5.

## 4. Promising discovery?

**None yet — awaiting CI.** The Priority-0 leaning in §2, if CI confirms it, is an integrity resolution (it *unblocks* trust in Batch 001), not a decoding step, and does not by itself promote this batch. Promotion requires a CI-verified prize hit, a plaintext-gate pass with controls, or an equivalent gate event per the program. Flagged for CI attention, in order: (1) B01 verdict + claimed-address diagnostic; (2) any recheck hit in B03–B06 (would mean Batch 001's oracle really did miss it); (3) B07/B08 hits or a yin-yang observable pass; (4) B10 census COMPLETE.

## 5. What CI must verify — and the exact ci.yml change recommended

**Recommended change to `.github/workflows/ci.yml` (parent applies):** replace the single "Run Experiment 073 probes" step with a two-phase step set, keeping everything else (checkout, pip cache, dependency install, repository tests) unchanged:

1. **Phase 1 (parallel):** run `experiments/073-*/scripts/a10_oracle_audit.py` **only** from 073 (it must stay in the per-push run until it passes green against the fixed oracle; the other 073 probes may be dropped from per-push runs), plus **all** `experiments/074-*/scripts/*.py` **except** `b10_controls_census.py` — background + wait, same pattern as the current step. This set includes `oracle_verified.py`, whose direct execution runs its self-check (desired).
2. **Phase 2 (sequential, after Phase 1):** run `experiments/074-*/scripts/b10_controls_census.py` alone, so the census reads the B03–B06 reports written in Phase 1 of the *same* run instead of racing them.
3. **Artifact upload:** extend the upload path to `experiments/074-*/results/*.json` (keep the 073 path), artifact name `experiment-073-074-results`.

CI checklist for the parent: repo tests pass; B01 report `verdict` names a defective side and X/Y pubkey agreement booleans are read exactly; B02 `all_pass`; fixed A10 exits 0; B03–B06 hit counts read exactly (any hit = prize gate: report the fact + form + address + serialization only); B07/B08 hit counts and B08's yin-yang observable result; B09 regression passes; B10 census verdict (COMPLETE expected only with Phase 2 ordering above).

## 6. Files produced / edited by this batch

- `agents/B01.md` … `agents/B10.md` (10 files)
- `scripts/`: `oracle_verified.py` (shared module), `b01_oracle_crosscheck.py`, `b02_oracle_verified_probe.py`, `b03_recheck_a02_a03.py`, `b04_recheck_a04.py`, `b05_recheck_a05_a06.py`, `b06_recheck_a07_a08.py`, `b07_prime_reinsertion.py`, `b08_zeroing_yinyang.py`, `b09_salphaseion_slice_regression.py`, `b10_controls_census.py` (10 probes + 1 module)
- Edited: `experiments/073-positional-decoder-2026-11-29/scripts/a10_oracle_audit.py` (B02, minimal), `scripts/analyze_salphaseion.py` (B09, one slice + comment)
- `REPORT.md`, `CONTINUE.md`, `BATCH_LOG.md` (updated), `INVESTIGATION_PROGRAM.md` §5 register row added
- `results/` — empty until CI runs

## CI verdict — Batch 002 (run 46279662103, head 3b33511) — CI SUCCESS, 17s

All steps success: repository tests, phase-1 probes, phase-2 census step.

- **Priority-0 SETTLED:** B01 verdict (CI): `embedded_A10_k2_compressed_known_vector_defective_no_implementation_defective`. X/Y pubkeys identical for all 12 scalars; Z addresses agree; B02 oracle self-check all-pass, k=1..10 agreement all true; fixed A10 now reports **vectors 3/3**.
- **Batch 001 negatives are now VERIFIED:** rechecks with the verified oracle — B03 A02 120/480 hits 0, A03 44/176 hits 0; B04 A04 132/528 hits 0, score-gate passes 0; B05 A05 96/192 + A06 70/210 keys/420 addresses hits 0; B06 A07 12/48 + A08 54/216 hits 0.
- **New families negative:** B07 prime reinsertion 16 materials / 48 scalars, hits 0; B08 zeroing/yin-yang 58 materials / 116 checks, yin-yang reached 0, hits 0.
- **B09 slice regression PASS:** source slice [195,765], LEAD91/TAIL570 hashes OK, old slice hashes differ.
- **B10 census INCOMPLETE — paperwork defect, not a missing recheck:** all 4 recheck reports present, controls pass, 6/7 families matched. A05 unmatched only because the census scope picker selected `controls.a05_bifid_roundtrip` (document order) instead of `families.a05_bifid2.counts` (materials 96, addresses_derived 192 — both correct in B05's report). Fix round: scope picker now prefers a dict carrying `counts`; census re-verified in the next CI run.
