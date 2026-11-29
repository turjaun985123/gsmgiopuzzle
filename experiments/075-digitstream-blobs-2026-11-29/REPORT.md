# Report — Batch 003 / Experiment 075: Wrong-Stream Rerun + Digit-Stream/Final-Blob Branch

Date: 2026-11-29 · Status: **WRITTEN, AWAITING CI** · Puzzle: **NOT SOLVED**
Agents: **10 / 10 actually ran** (C01–C10, parallel batch) · Local execution: **none** (all probes are CI-only) · This batch is **not** called a wave (see §4).

Basis: 074 CONTINUE branches 3+4. CI-verified going in: oracle derivation correct (embedded k=2 vector defective — it is the k=3 compressed address); Batch 001's 528 materials verified negative (census COMPLETE, runs 46279662103 + 46279764748); B07/B08 prime reinsertion/zeroing negative with no near-structure; SalPhaseIon slice is [195:765]; `oracle_verified.py` (074) is the only permitted derivation path.

## 1. Per-agent summary

| Agent | Assignment | Probe script | Declared scope | One-line finding (pre-CI) |
|---|---|---|---|---|
| C01 | Wrong-stream consumer census | `c01_wrong_stream_census.py` | Whole-repo scan; controls PC1–PC4 | Exactly **one producer** (pre-fix `analyze_salphaseion.py`) and **one derived output** (`region_analysis.json`, only 2 fields affected); **zero downstream code consumers** — every LEAD91/TAIL570 user used the correct [195:765] registry slice. |
| C02 | Fixed-stream rerun + byte diff | `c02_fixed_stream_rerun.py` | 5 analyses identified / 3 rerun / 2 not rerun (documentary, with reasons); supplementary gate 4 materials × 2 ser × 2 targets = 16 comparisons via oracle only | Only 2 values change (`digit_stream_sample`, `digit_stream_a1zhex` in `region_analysis.json`); all structural fields and every downstream conclusion **stand**. Changed-conclusions list in §2. |
| C03 | Final-blob inventory | `c03_blob_inventory.py` | 50 entries = 39 files + 10 decoded/virtual + 1 documented-only | Exactly **6 distinct block-aligned Salted__ ciphertexts** (phase2 672 B, phase3 4112 B, phase3.2 2448 B, Cosmic 1344 B, BLOB128 96 B, p32 lock 96 B) plus the 1327 B Cosmic payload; small-blob fragment forms are provably not block-aligned (see C06). |
| C04 | Digit streams as decryption material | `c04_digitstream_decrypt.py` | 7 blobs × 14 materials × 4 forms = **392 declared; 156 applicable attempts; 236 skipped with per-combination reasons** | All 156 applicable attempts expected negative (pre-CI); B3/B4/B6 unattemptable by any aligned AES-CBC form without invented padding/truncation. Controls: Phase-2 causality decrypt, planted blobs under all 4 forms, shifted-by-one negative — any control failure aborts as inconclusive, never negative. |
| C05 | Digit streams positional vs blobs | `c05_digitstream_positional.py` | 8 blobs × 2 streams × 5 encodings × 4 ops × 2 forms = **640 outputs**; ≤2,560 address checks (expected executed 1,280) | Expected 0 prize hits, 0 plaintext scoring-half passes (pre-CI). Position 0 only; planted-XOR control must recover exactly; shifted-by-one is a negative control only. |
| C06 | Small-blob / #108 fragment branch | `c06_smallblob_fragment.py` | 9 combinations arithmetised; **1 included** (A+z+B); 12 decrypt attempts (3 candidates × 2 encodings × 2 EVP hashes) | #108 conclusion **unchanged** (typos are a no-op; literal A+B = 79 CT bytes, mod 16 = 15, excluded-by-arithmetic). But FINAL_SOLUTION.md's "cannot be AES-CBC input" framing is superseded for the region-map assembly **A+z+B** (128 chars → 96 B → 80 CT, mod 16 = 0) — the only tested combination. Caveat: the A09 scoring half needs ≥128 scored chars vs max 80 B plaintext, so a scoring-half pass is arithmetically impossible; padding-valid plaintext is reported as a lead, gate not relaxed. |
| C07 | Prime-basics closure audit | `c07_prime_closure_audit.py` | Recomputed distributions from the two 074 CI JSONs only | No near-structure: B07 records **no score field at all** (hits 0/48); B08 yin-yang reached **0/42 ops**, 0/25 half-sum pairs equal, min gap **82**, median 158, mean 163.76, closest relative diff ≈2.91%. Closure appended to `dead_ends.md` as **Dead End #47** (scope: enumerated sets only). |
| C08 | Root-docs record | — (records task; no probe, reason stated in C08.md; appends verified by read-back) | 2 appends | `discoveries.md` **Discovery #78** (corrected k=2 provenance; oracle settled) + `evidence.md` **CLM-049** (CI-observed facts) — append-only, dated 2026-11-29, citing runs 46279662103 + 46279764748. |
| C09 | Controls for C04/C05 | `c09_blob_controls.py` | 6 controls (2 planted, 3 shift-by-one negatives, 1 EVP known-vector) | Planted AES blob + planted XOR stream built on a gate-passing-by-construction 256-char synthetic plaintext; negatives fail deterministically (XOR Δ0x09 argument; AES header/wrong-key rejection). Exit 1 if any control fails — deliberate, differs from census discipline. |
| C10 | Oracle guard + census | `c10_oracle_guard_census.py` | Lexical guard V1–V6 over all 075 probes + runtime census of C04–C06 | Guard recognises the 074 `oracle_verified` import-by-path API; any local EC = FAIL by file/line. Census COMPLETE only if C04–C06 reports present with declared counts matched. **Must run in Phase 2** (see §5). Recorded-never-asserted (exit 0, failures as data). |

## 2. C02 changed-conclusions list (the batch's key output)

1. **CHANGED (value only):** committed `digit_stream_sample` in `derived/transcriptions/salphaseion/region_analysis.json` is the shifted stream's first 60 chars (`afaedg…`), not TAIL570's (`faedg…`).
2. **CHANGED (value only):** committed `digit_stream_a1zhex` is a decode of the shifted stream (the prepended digit shifts every two-digit pairing; both decodes 285 bytes), not a decode of TAIL570.
3. **STANDS:** all structural fields of `region_analysis.json` and `discoveries.md` #2's divergence conclusions, byte-for-byte.
4. **STANDS:** every downstream / registry-based conclusion — no repo analysis ever consumed the two wrong values (C01 census concurs: zero downstream code consumers).
5. **Note:** the on-disk `region_analysis.json` still holds the old values until the B09-fixed script is re-run in CI; C02 did not edit that derived file.

**Does any changed conclusion open a new decoding step? NO — explicitly.** Both changes are pure corrections of values nobody built on. The fixed-stream/blob relationship remains exactly the pre-registered C04/C05 assignment, not a step opened by C02.

## 3. Cross-agent reconciliation notes (read the CI JSONs with these in mind)

- **Blob sets differ by design, not by error:** C03's inventory is the exhaustive catalogue (50 entries; 6 aligned Salted__ + payload + fragments + excluded-with-reasons). C04 declared 7 blobs and C05 declared 8 — overlapping but not identical working subsets, each declared up front in its agent file. C10's census checks declared-vs-executed *within* each report; it does not harmonise the subsets.
- **A+z+B is covered twice, deliberately from two angles:** as C04 blob B5 (digit-stream password forms) and as C06's sole included combination (3 candidate passwords × EVP forms). A hit in either is the prize gate; duplication is corroboration, not waste.
- **C06 gate caveat:** for the 80-byte-max A+z+B plaintext, the A09 scoring half cannot pass by construction (≥128 scored chars required). Judge C06 by padding validity + verbatim recorded scores + oracle readings, not by a scoring-half pass.
- **C03 cautions carried forward:** `small_blob_fixed.bin` is byte-identical to `small_blob.bin` (the #108 "fix" changed no bytes); the Chain-4 mystery blob (1168 B) is documented-only with no bytes in-repo and is excluded from targets; `artifact_inventory.md`'s `cosmic_duality.txt` size/hash record is stale vs the on-disk file (decoded blob still matches the live capture); the p32 source lines measure 129 chars concatenated vs the recorded 128 — C03's JSON records the measured count.

## 4. Promising discovery?

**None yet — awaiting CI.** Nothing pre-CI meets the program gate. The closest items, in order of CI attention: (1) any prize hit or gate-passing plaintext in C04 (156 attempts), C05 (640 outputs), or C06 (12 attempts on A+z+B — the one genuinely new well-formed object this batch surfaces); (2) C09 controls — if any control fails, the corresponding family verdict is inconclusive, not negative; (3) C10 guard/census verdicts; (4) C01/C02/C03/C07 audits confirming their pre-CI counts in CI. The A+z+B assembly's well-formedness is a correction of framing, not a decoding step, and does not by itself promote this batch.

## 5. What CI must verify — and the exact ci.yml change recommended

**Recommended change to `.github/workflows/ci.yml` (parent applies):** keep checkout, pip cache, dependency install, and repository tests unchanged. Keep the existing Phase 1 guard set — repo tests + 073 `a10_oracle_audit.py` + 074 `oracle_verified.py` self-check / B01 — they are the oracle guard and stay in every run. Then:

1. **Phase 1 (parallel, extend the existing parallel step):** add all `experiments/075-*/scripts/*.py` **except** `c10_oracle_guard_census.py` — i.e. c01, c02, c03, c04, c05, c06, c07, c09 run in the same background + wait pattern alongside the current 073 A10 + 074 (except B10) set.
2. **Phase 2 (sequential, after Phase 1):** extend the existing census step to run **both** censuses, in order: `experiments/074-*/scripts/b10_controls_census.py` (existing) **then** `experiments/075-digitstream-blobs-2026-11-29/scripts/c10_oracle_guard_census.py` alone, so C10 reads the C04–C06 reports written in Phase 1 of the *same* run instead of racing them (the B10 lesson from Batch 002).
3. **Artifact upload:** extend the upload path with `experiments/075-*/results/*.json` (keep 073/074 paths) and rename the artifact to `experiment-073-074-075-results`.

CI checklist for the parent: repo tests pass; A10 + oracle self-check/B01 still green; C01 census counts (1 producer / 1 derived output / 0 downstream code consumers); C02 changed-values-only verdict + fidelity control (old-stream regeneration reproduces committed `region_analysis.json`); C03 inventory counts (50 entries, 6 aligned Salted__); C04 controls all pass **before** reading its 156-attempt hit count; C05 planted-XOR control pass + hit count over 640 outputs; C06 arithmetic table + 12-attempt outcome on A+z+B; C07 closure audit assertions; C09 all 6 controls pass (exit 0); C10 guard PASS + census COMPLETE in Phase 2. Any exact prize match = report only the fact + form + address + serialization.

## 6. Files produced / edited by this batch

- `agents/C01.md` … `agents/C10.md` (10 files)
- `scripts/`: `c01_wrong_stream_census.py`, `c02_fixed_stream_rerun.py`, `c03_blob_inventory.py`, `c04_digitstream_decrypt.py`, `c05_digitstream_positional.py`, `c06_smallblob_fragment.py`, `c07_prime_closure_audit.py`, `c09_blob_controls.py`, `c10_oracle_guard_census.py` (9 probes; C08 is a records task with no probe, reason stated in C08.md)
- Root appends (append-only): `discoveries.md` Discovery #78 (C08), `evidence.md` CLM-049 (C08), `dead_ends.md` Dead End #47 (C07)
- `REPORT.md`, `CONTINUE.md`, `BATCH_LOG.md` (updated), `INVESTIGATION_PROGRAM.md` §5 register row (CI still pending)
- `results/` — empty until CI runs

## CI verdict — Batch 003 (runs 46280426604 → 46280601977 → 46280774435)

Final state: **CI SUCCESS, census COMPLETE, guard PASS** (run 46280774435, 20s). Fix rounds were probe/census defects only (C03 text decoding, C04 B6 padded decode + control criterion, C05 read_text kwarg ×2, C10 census unpacking + explicit expectations) — no family result changed between runs.

- C01/C02 PASS: wrong-stream damage = 1 producer, 1 derived output, 0 consumers; 2 values changed, no new decoding step.
- C03 PASS: 50-entry inventory; 6 distinct block-aligned Salted__ ciphertexts.
- C04: 392 declared / 156 attempted / 236 skipped, gate passes 0, hits 0, controls PASS.
- C05: 640 outputs / 2,560 checks, hits 0, planted control recovered.
- C06: 9 combos, 1 tested (A+z+B), 12 attempts, hits 0. The single padding-valid attempt (five-token concat, EVP-MD5, direct) scores coverage 0.0 — chance padding, not plaintext.
- C07 closure PASS (Dead End #47 stands). C09 controls all pass. C10 guard PASS, census COMPLETE (explicit expectations).
- Root records appended: Discovery #78, CLM-049, Dead End #47.

**Verdict: ALL VERIFIED NEGATIVE — Branch 4 of the 075 CONTINUE tree. Batch 003 is NOT a wave.**
