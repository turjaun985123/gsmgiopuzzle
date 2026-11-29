# Report — Batch 001 / Experiment 073: Positional Decoder

Date: 2026-11-29 · Status: **WRITTEN, AWAITING CI** · Puzzle: **NOT SOLVED**
Agents: **10 / 10 actually ran** (A01–A10, parallel batch) · Local execution: **none** (all probes are CI-only) · This batch is **not** called a wave (see §4).

## 1. Per-agent summary

| Agent | Assignment | Probe script | Declared candidates | One-line finding (pre-CI) |
|---|---|---|---|---|
| A01 | Primary-source census of positional rules | — (none proposed, by design) | 0 | No primary text fixes a testable positional decoder; the only primary-supported programme is the unparameterised "reinserting the prime basics" (primes {2,3,5,7}, an unspecified "zeroed out" step, `matrixsumlist`, `lastwordsbeforearchichoice`, yin-yang milestone). Columnar / route / 16×16 / yin-yang-split / prime-position rules have **no** primary support. |
| A02 | Columnar transposition on even256 | `scripts/a02_columnar.py` | 30 outputs → 120 materials → 480 comparisons | Widths {7,14,16,91,103} × key words LEAD/BTCSEED/SHAKMODEST (cyclic tile, stable ranking) × 2 directions; forms = sha256, sha256-reversed-digest, first32-ascii, last32-ascii; key=1 control asserted in-script. |
| A03 | Route / path readings | `scripts/a03_routes.py` | 22 paths → 44 materials → 176 comparisons | Only the 16×16 grid is primary-justified (256 = 16², 072 row sizes); 2 serpentine + 16 spiral + 4 diagonal paths. Knight tours **omitted** — any tour needs an invented start/tie-break. Up to 8 materials may duplicate under reversed-form pairing; script reports the deduplicated count. |
| A04 | Selector-driven substitution | `scripts/a04_selector_shift.py` | 66 variants → 132 materials → 528 derivations | Selector maps (rank 0–3, letter-value 1–4, prime-as-**additive-shift** 2/3/5/7 — explicitly distinct from 072's exhausted prime bit-*selection*) + Vigenère/Beaufort/variant-Beaufort keystreams from LEAD/BTCSEED/SHAKMODEST/CAUSALITY/THESEEDISPLANTED (repeating + autokey). Pre-registered plaintext gate: ≥40 declared digraphs **and** vowel ratio 0.35–0.50. |
| A05 | Second Bifid / Polybius pass | `scripts/a05_bifid2.py` | 48 variants → 96 materials → 192 addresses | 3 primary squares (LEAD/BTCSEED/SHAKMODEST) × periods {7,9,91,full} × {encrypt,decrypt} × {payload256, paired512}; reuses 069 `bifid_audit.py` / `sal_bifid.py` conventions and the 25-letter alphabet (J omitted); key=1 + Bifid round-trip controls in-script. |
| A06 | Numeric-stream positional arithmetic | `scripts/a06_numeric.py` | 14 base streams + 28 extractions → 70 materials → 210 keys → 840 comparisons | Maps A0Z25 / A1Z26 / Bifid LEAD-square rank (mod 25); differences, cumulative sums, payload±selector streams; prime-indexed extraction at **original** 0-based and 1-based offsets (each length 54, offsets never reset). |
| A07 | SalPhaseIon digit streams | `scripts/a07_digitstreams.py` | 2 streams × 2 mappings × 3 rules = 12 materials → 48 checks | The two streams **can** be re-derived byte-for-byte from the primary capture: LEAD91 = compact[0:91] (sha256 `71fe4625…c5ca`), TAIL570 = compact[195:765] (sha256 `066191b4…f3c2`); authoritative registry = `experiments/sal_final_search/sal_regions.json`. Rules: mod26-add, XOR-ascii, full interleave; position-0 alignment only, no fitted offsets. Probe fails loudly in CI if any cross-check disagrees. |
| A08 | Yin-yang / half-split operations (new forms only) | `scripts/a08_halfsplit.py` | 46 labelled streams → ≤92 materials | Half-interleave (8), half-concat/swap (7), odd/even interleave (7), odd/even concat (8), B/C-vs-D/E partition concat + remainder-interleave (16); identities excluded. Exhausted 070–072 forms explicitly listed and excluded in A08.md. |
| A09 | Controls & statistics | `scripts/a09_controls.py` | Controls (no candidates) | Generic planted columnar self-test, bijection/inverse round-trip design, selector-preserving shuffle null (declared seed 20261129; 2,000-trial screening null in-script, 10,000 declared for judging, 100,000 = 072 standard), pre-registered plaintext threshold (≥128 contiguous chars, word-coverage ≥0.65, above shuffle max, planted/inverse pass required). Negative control: sha256(payload) matches neither target. |
| A10 | Prize-gate oracle audit | `scripts/a10_oracle_audit.py` | Audit vectors (no candidates) | `scripts/derive_address.py` derivation is mathematically correct (both serializations); target constants match character-for-character across program, protocol and 069 oracle. **Risks flagged:** 069 oracle imports `base58`/`coincurve`, which `pyproject.toml` does **not** declare — a clean CI install cannot import it (all 073 probes therefore use stdlib-only derivation); 069 `gate()` embeds full `key_hex` in hit records — batch reports must redact to hash + address + serialization. Causality control omitted: its exact key material is not stated in-repo. A10's leak scan runs in CI (scripts dir was empty at its audit time). |

**Declared totals (pre-CI, generated counts):** ≥566 candidate materials across A02–A08 (A08 is an upper bound of 92; A03's deduplicated count is reported by its script), each checked against **both** targets × **both** serializations, plus A06's expansion to 210 candidate keys. Every probe includes the positive control (private key 1 → compressed `1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH`, uncompressed `1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm`) and writes a JSON report under `results/`.

## 2. Coordinator integration fixes (logged, not agent work)

1. A05 and A07 initially wrote their probes to the repo-root `scripts/` folder. Both were **moved** to `experiments/073-positional-decoder-2026-11-29/scripts/`.
2. Both scripts resolved the repo root as `parents[1]` (correct only at the root location). Fixed to `parents[3]`; A07's derivation-module path fixed to `ROOT/scripts/derive_address.py`. No logic changed.
3. Verified by inspection (no execution): all 9 probe scripts contain both target strings character-for-character; the only banned-token hit in the folder is A10's own scan list (self-excluded in its code).

## 3. Negatives established by this batch (documentary, pre-CI)

- **A01:** no primary instruction parameterises a positional decoder — every rule in A02–A08 is therefore a *hypothesis family*, not a primary instruction. Any hit must still pass the prize/plaintext gates plus A09 controls before it means anything.
- **A03:** knight tours and non-16×16 grids have no primary justification and are excluded, not merely untested.
- **A10:** the 069 oracle is not CI-importable as-is (undeclared `base58`/`coincurve`); the "causality" control address has no stated key material in-repo.

## 4. Promising discovery?

**None yet — awaiting CI.** Two items are flagged as *candidates* for that label, pending CI verification only:

1. **A07's off-by-one correction:** `scripts/analyze_salphaseion.py` defines its digit stream as `full[194:764]`, which prepends MID104's final character and drops TAIL570's last character versus the registry spans [195:765]. If CI confirms A07's byte-for-byte re-derivation, this is a real correction to an existing analysis script — but it is **not** a decoding step and does not by itself promote this batch.
2. **A01's census constraint** narrows Batch 002 to the one primary-supported programme (prime reinsertion + zeroing + yin-yang), if CI leaves A02–A08 negative.

No probe result exists yet. A hit, a control failure, or a plaintext-gate pass can only be known from the CI run.

## 5. What CI must verify (`.github/workflows/ci.yml`)

1. `python -m pytest tests/test_repository.py -q` passes.
2. Each of the 9 probes in `experiments/073-positional-decoder-2026-11-29/scripts/` runs to completion (job fails if any probe errors) and writes its `results/aXX_*_report.json`.
3. In every report: positive control = pass; hit count read exactly (any exact target match = prize gate — report the **fact** only, never a key).
4. A09 report: planted self-test, inverse checks, screening-null p-value, negative control.
5. A10 report: known-vector checks, per-script banned-token scan, target-string presence per script.
6. A07 report: stream length/alphabet/raw/sha cross-checks against `sal_regions.json` all pass (or the probe fails loudly, which is itself a finding).

## 6. Files produced by this batch

- `agents/A01.md` … `agents/A10.md` (10 files)
- `scripts/a02_columnar.py`, `a03_routes.py`, `a04_selector_shift.py`, `a05_bifid2.py`, `a06_numeric.py`, `a07_digitstreams.py`, `a08_halfsplit.py`, `a09_controls.py`, `a10_oracle_audit.py` (9 probes; A01 is a census with no probe, by design)
- `REPORT.md`, `CONTINUE.md`, `BATCH_LOG.md` (updated)
- `.github/workflows/ci.yml` (repo root, new)
- `results/` — empty until CI runs

## CI verdict — Batch 001 (run 46272963883, head 90eda8d)

Repository tests: **PASS** (279 evidence entries hash-checked; portable-path +
pycache fixes in fix rounds 2–3). All 9 probes ran. **Total hits: 0.**

| Probe | Materials | Comparisons/checks | Control | Hits |
|---|---:|---:|---|---:|
| A02 columnar | 120 | 480 | PASS | 0 |
| A03 routes | 44 (28 unique) | 176 | PASS | 0 |
| A04 selector-shift | 132 | 528 derivations, 0 score-gate passes | PASS | 0 |
| A05 bifid2 | 96 | 192 addresses, roundtrip 24/24 | PASS | 0 |
| A06 numeric | 70 | 420 addresses (210 keys) | PASS | 0 |
| A07 digitstreams | 12 | 48 | PASS | 0 |
| A08 half-split | 54 | — | PASS | 0 |
| A09 controls | integrity/planted/inverse/oracle all True; row stat 414.9998 reproduced; screening null p=0.001999 (2,000 trials) | — | PASS | — |
| A10 oracle audit | vectors **2/3** | scripts scanned 8/8, banned tokens 0 | **FAIL — see below** | — |

**Critical open item (Batch 002, priority 0):** A10's k=2 compressed known
vector FAILED — expected `1CUNEBjYrCn2y1SdiUMohaKUi4wpP326Lb`, stdlib
derivation produced `1cMh228HTCiwS8ZsaakH8A8wze1JR5ZsP`; k=1 vectors pass in
both serializations. Until an independent cross-check (e.g. the `cryptography`
library's SECP256K1) in CI establishes whether the expected vector or the
shared stdlib derivation is wrong for k>1, **all Batch 001 negative results
are provisional** — a derivation bug that is invisible at k=1 could produce
false negatives for real candidate scalars. This is an integrity finding,
not a decoding discovery; the batch is **not** promoted to a wave.

**A07 correction confirmed in CI:** digit streams re-derive byte-for-byte as
LEAD91 = compact[0:91], TAIL570 = compact[195:765] (registry slices), so the
`full[194:764]` slice in `scripts/analyze_salphaseion.py` is inconsistent
with the registry — correction logged for Batch 002.

Result JSONs from the CI artifact are committed under `results/`.
