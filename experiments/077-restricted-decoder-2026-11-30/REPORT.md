# Report — Batch 005 / Experiment 077: Restricted Positional Decoder, Columns {4,9} × Classes {B,D}

Date: 2026-11-30 · Status: **WRITTEN, AWAITING CI** · Puzzle: **NOT SOLVED**
Agents: **10 / 10 actually ran** (E01–E10, parallel batch) · Local execution: **none** (all probes are CI-only) · This batch is **not** called a wave — it converts only on a CI-verified prize hit or control-verified plaintext (program §5).

Basis: 076 CONTINUE Branch 2 (Batch 004 closed CI-verified, run 46352374387: the even256 order signal localised to columns {4,9} and selector classes {B,D}, refined p 0.00070 full256 / 0.00090 after_Z, D09 controls all pass — the programme's first promising discovery). This batch tests whether the letters at the localised positions form a decodable subsequence, using only primary-supported readings inside the restriction. `oracle_verified.py` (074) remains the only permitted derivation path.

## 1. Per-agent summary

| Agent | Assignment | Probe script | Declared scope | One-line finding (pre-CI) |
|---|---|---|---|---|
| E01 | Extraction census | `e01_extraction_census.py` | 14 subsequences (2 objects × 7 sets) | Restricted sets built byte-exactly from `order_report.json`; lengths: full256 cols-only 32, classes-only 115, cols∩classes 12, col4 16, col9 16, B 51, D 64; after_Z 26 / 95 / 11 / 13 / 13 / 43 / 52. In-CI assertions: the copied 072 statistic reproduces 414.9997557997558 / 350.7997228465978, and set-length arithmetic (cols = col4+col9; classes = B+D; intersection ≤ parents) — all four other extraction agents independently counted identical lengths. Sole Z is at payload index 44, so after_Z = indices 45–255. |
| E02 | Direct readings | `e02_direct_readings.py` | 28 streams (14 × fwd/rev); 28 gate evaluations; 58 oracle materials; ≤232 address comparisons | Each stream read as text (A09 gate, copied verbatim from 076 D08), plus oracle checks on sha256(stream), sha256(A1Z26 digit stream), and the raw ASCII iff exactly 32 bytes (only full256 cols-only qualifies, fwd+rev = the 2 raw materials). Controls: oracle self-check, known-material derivation, planted gate-passing sentence. |
| E03 | Bifid readings | `e03_bifid_readings.py` | 112 outputs (14 × LEAD square × periods {7,9,91,full} × {decode,encode}); 112 sha256 materials + 8 direct-32 materials | Established LEAD-square Bifid machinery copied from 073 A05; gate on every output; oracle checks per output. Controls: oracle self-check; planted-string Bifid round-trip at period 7. Letters outside the Bifid alphabet are counted per subsequence and abort the run if non-zero (expected zero — the payload alphabet has no J). |
| E04 | Order readings | `e04_order_readings.py` | 14 subsequences × 5 measure groups; 126 word checks (14 × 9 primary words) | Per subsequence: ascending runs, inversion count/fraction vs its own sorted order, longest ascending run, repo structured score (verbatim from 075 C05 ← 073 A09), and exact/anagram/subset-bag matching against BTCSEED, SHAKMODEST, THESEEDISPLANTED, CAUSALITY, PRIVATEKEY, TAKETHEPRIVATEKEY, YINYANG, MATRIXSUMLIST, LASTWORDSBEFOREARCHICHOICE. An exact/anagram match triggers an oracle check of sha256(word) (4 comparisons). Controls: sorted/reversed synthetic strings and a planted LISTEN/SILENT anagram pair. |
| E05 | Column-pair interplay | `e05_column_pair.py` | 2 objects × 4 streams = 8 streams; 6 gate checks; ≤13 oracle materials; ≤52 comparisons | Streams per object: col4/col9 interleaved, col9-block-then-col4, row-wise digraph string, digraph A1Z26 decimal stream. Gate on the three text streams; oracle on sha256 of all four (+ raw ASCII iff 32 bytes — full256 text streams are exactly 32). Controls: oracle self-check + a hand-computed 2-row synthetic grid (col4="EU", col9="JZ", interleave/digraph="EJUZ", block="JZEU", A1Z26="5102126"). |
| E06 | Class-restricted payload | `e06_class_restricted.py` | 4 streams (2 objects × {removed, replaced}); 16 Bifid outputs; 20 gate evaluations; 20 oracle readings | Stream A = classes-only (duplicates E02/E03 scope by PROTOCOL assignment, run anyway). Stream B = full object length (256/211) with non-{B,D} positions replaced by their aligned selector letter (C/E) — the only marker the primary data provides at those positions; justification stated in E06.md. Direct gate + LEAD-square Bifid decode at {7,9,91,full} per stream. Controls: oracle self-check, Bifid round-trip, stream-B length assertion. Stream B is the batch's only ≥128-char restricted text, hence the only E02/E03-style reading whose verbatim gate can pass by construction. |
| E07 | Key-material readings | `e07_key_material.py` | 42 materials × 6 blobs × 2 EVP digests = **504 attempts** | Materials: each of the 14 subsequences as (i) ASCII password, (ii) sha256-hex password, (iii) A1Z26 digit-string password. Blobs: the 6 block-aligned Salted__ ciphertexts from the 075 C03 inventory, each re-derived and pinned by size/sha256/salt in-script. Established EVP forms only (AES-256-CBC, EVP md5 + sha256); strict PKCS#7 + the C04 gate on padding-valid outputs; gate passes recorded by plaintext hash+length only; no oracle checks (outputs are plaintext candidates). Controls (run first, exit 1 on failure): phase2/causality known decrypt asserted exactly (648 B, sha256 e2f9dd65…593a, cited from 075 C04 + C03), and a planted encrypt→decrypt round-trip under a restricted material. |
| E08 | Second-order statistics | `e08_second_order.py` | 6 primary cases × 10,000 permutations; residual threshold p < 0.05/6 ≈ 0.008333; deeper LOO conditional | Cases: {cols-only, classes-only, cols∩classes} × {full256, after_Z}; restricted subsequence keeps original row groups (index //16) and selector classes; conditional null shuffles within selector class only (seed 20261129). Deeper step runs **only** for residual cases: D04-pattern leave-one-out over sub-column residues mod 32 ({4,20}/{9,25}) and mod 64 ({4,20,36,52}/{9,25,41,57}). Controls: full-object statistic reproduction (1e-6), a seeded shuffled restricted subsequence that must NOT show residual signal (else the method is flagged miscalibrated and no signal is claimed), fast/exact score equivalence at 1e-8 when the deeper step runs. |
| E09 | Controls | `e09_controls.py` | 4 assertions (P1–P3, N1, U1) on a synthetic payload | Synthetic payload = seeded shuffle of the real letter bag, real selector kept; the cols∩classes intersection has only **12 positions**; a 12-letter planted gate-text is written there in order. P1 extraction recovers the plant exactly; P2 gate passes on it; P3 oracle self-check + sha256(recovered) derives; N1 a seeded shuffle of the recovered subsequence must fail the gate; U1 extraction from the unplanted payload must not pass the gate. Gate-length adaptation (see §3) is recorded transparently in the report. |
| E10 | Oracle guard + census | `e10_oracle_guard_census.py` | Guard: 28 lexical patterns over all 077 scripts; census: 9 reports, explicit expectations only | D10 architecture carried over (self-exclusion, self-tests per pattern, recorded-never-asserted, exit 0). Forbidden imports now include scipy alongside base58/coincurve; a new V7 check catches bare derivation calls not routed through `oracle_verified`. Census: presence/readability of E01–E09 reports, declared==executed equality wherever both objects exist, controls.all_pass must be true where present, and pinned fields — E02 streams = 28, E03 bifid_outputs = 112, E07 attempts = 504 (in its `counts` object) — each applied only to the producing agent's own declared field; an absent pinned field makes the census INCOMPLETE with the reason named. **Must run in Phase 2.** |

## 2. Headline questions CI will answer

1. **Any prize hit?** Oracle comparisons: E02 ≤232, E03 ≤480 (120 materials × 4), E04 ≤4 per word-match trigger, E05 ≤52, E06 ≤80. Any exact target match in any `hits[]` is the acceptance gate (077 CONTINUE Branch 1).
2. **Any gate-passing reading?** Realistically reachable only where length permits: E06 stream B (256/211 chars, direct + 8 Bifid outputs), E07 padding-valid outputs under the C04 gate (504 attempts), and E04's word-match triggers. E02/E03/E05 verbatim A09 scores are recorded for all streams but the scoring half presupposes ≥128 scored chars, which no cols-only/classes-only subsequence reaches (max 115) — a negative there is a *recorded score*, not a gate verdict, and the CONTINUE tree treats it accordingly.
3. **E08's residual-signal verdict** (the batch's statistical headline): per case, p vs the pre-registered 0.008333 threshold. Residual signal in a case → its deeper LOO localisation over mod-32/64 sub-columns is already in the same report. No residual anywhere → "the restriction fully explains the signal at this statistic," recorded by E08 itself.

**Promising discovery: none yet — awaiting CI.** Nothing pre-CI meets the program gate; no reading has been executed anywhere.

## 3. Cross-agent reconciliation notes (read the CI JSONs with these in mind)

- **Extraction counts agree across five independent constructions.** E01, E02, E03, E06 and E07 each re-derived the restricted subsequences from `order_report.json` and counted identical lengths (full256 32/115/12/16/16/51/64; after_Z 26/95/11/13/13/43/52). E01 additionally asserts the set arithmetic in CI. A CI disagreement between any two reports on these lengths is therefore a construction defect, not a data ambiguity.
- **The A09 gate's ≥128-char presupposition shapes what "gate pass" can mean in this batch.** E02 (28 streams, max 115 chars), E03 (112 outputs, max 115) and E05 (streams ≤32) record the verbatim scoring half without asserting it; their negatives must not be read as "gate failed" in the acceptance sense. The acceptance-relevant gate verdicts are E06 stream B, E07's C04-gate results, and E04's exact/anagram triggers. This follows the 075 C06 precedent (scoring half cannot pass at ≤80 B by construction; judge by the applicable criteria, stated in advance).
- **E09's gate adaptation is a control-internal necessity, disclosed in advance.** At intersection length 12 the verbatim gate can pass for *no* string, so a planted-control pass would be impossible and the control meaningless. E09 keeps A09's length-free criteria exactly (coverage ≥ 0.65, max char fraction ≤ 0.25) and replaces only the ≥128 presupposition with scored-length == text-length, recording both the verbatim score and the miniature verdict per reading. The adaptation is confined to E09's synthetic control; it does not change any real-data reading in E02–E06.
- **E07's phase2 control pins the known plaintext by hash, not by assumption** (648 B, sha256 e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a, from 075 C04's CI-verified control record). If E07's control fails in CI, all 504 attempts are inconclusive, not negative (CONTINUE Branch 4).
- **E10 pre-verified the pinned fields lexically against the landed scripts** (E02 declares `streams: 28`, E03 `bifid_outputs: 112`, E07 `counts.attempts` = 504) and hardened its census against a false-positive trap: same-named list fields (record collections) are recorded as non-count fields, not mismatches. E10's lexical pre-check also found no banned imports or bare derivation calls in E01–E09, so a clean Phase-2 run should give guard = PASS.
- **D08's declared-maximum caveat does not recur in the same form:** E02/E03/E05/E06 record executed oracle counts separately from declared maxima (a material counts only if the oracle judges it a valid scalar), and E10's census requires declared == executed only where a report carries both objects — read any INCOMPLETE verdict against the per-agent executed counts before treating it as more than paperwork (076 CONTINUE Branch 4 analogue).

## 4. Promising discovery?

**None yet — awaiting CI.** The batch converts to a wave only on a CI-verified prize hit or a control-verified sustained structured plaintext (program §5). The closest CI-attention items, in order: (1) any `hits[]` entry in E02/E03/E04/E05/E06; (2) E07 gate passes among 504 attempts (each is a candidate new instruction, to be re-verified per Branch 2 before being followed); (3) E06 stream-B gate passes (direct or Bifid); (4) E08 residual signal in any of the 6 cases, with its deeper localisation; (5) control failures (E01 reproduction, E07 phase2 control, E09 assertions), which make the corresponding families inconclusive rather than negative.

## 5. What CI must verify — and the exact ci.yml change recommended

**Recommended change to `.github/workflows/ci.yml` (parent applies):** keep checkout, pip cache, dependency install, repository tests, the existing Phase 1 guard set (073 A10 + 074 except B10 + 075 except C10 + 076 except D10) and the Phase 2 censuses (B10, then C10, then D10) unchanged. Then:

1. **Phase 1 (parallel, extend the existing parallel step):** add a fourth loop alongside the 074/075/076 loops, in the same background + wait pattern:
   ```sh
   for probe in experiments/077-*/scripts/*.py; do
     [ "$(basename "$probe")" = "e10_oracle_guard_census.py" ] && continue
     run_probe "$probe"
   done
   ```
   (Runs e01–e09 in parallel with the existing set. Note E08 runs 6 cases × 10,000-permutation nulls plus a conditional deeper LOO step, so this phase will take longer than the 076 phase; that is expected, not a hang.)
2. **Phase 2 (sequential, extend the existing census step):** rename the step to `Run census phase 2 (074 B10, then 075 C10, then 076 D10, then 077 E10)` and append the E10 line after the D10 line, so E10 reads the E01–E09 reports written in Phase 1 of the *same* run:
   ```sh
   python experiments/074-oracle-recheck-2026-11-29/scripts/b10_controls_census.py
   python experiments/075-digitstream-blobs-2026-11-29/scripts/c10_oracle_guard_census.py
   python experiments/076-order-signal-2026-11-29/scripts/d10_oracle_guard_census.py
   python experiments/077-restricted-decoder-2026-11-30/scripts/e10_oracle_guard_census.py
   ```
3. **Artifact upload:** add `experiments/077-*/results/*.json` to the upload path (keep 073/074/075/076 paths) and rename the artifact to `experiment-073-074-075-076-077-results`.

CI checklist for the parent: repo tests pass; A10 + B01/oracle self-check + C10 + D10 still green; **E01 exit code** (1 = statistic reproduction or length arithmetic failed → Branch 4) and its 14 subsequence lengths; E02 hits over 58 materials + controls; E03 hits over 112 outputs + round-trip control; E04 word-match types (any exact/anagram trigger + its oracle result) and the order measures; E05 hits + synthetic-grid control; E06 stream-B gate results + hits + controls; **E07 controls first** (phase2 known decrypt + planted round-trip), then padding-valid count and gate passes over 504 attempts; **E08 per-case p-values vs 0.008333**, the residual list, any deeper LOO localisation, and the shuffled-control calibration flag; E09 exit code (1 = a control assertion failed → the E01/E02 pipeline verdict is inconclusive); E10 guard PASS + census COMPLETE in Phase 2. Any exact prize match = report only the fact + form + address + serialization.

## 6. Files produced by this batch

- `agents/E01.md` … `agents/E10.md` (10 files)
- `scripts/`: `e01_extraction_census.py`, `e02_direct_readings.py`, `e03_bifid_readings.py`, `e04_order_readings.py`, `e05_column_pair.py`, `e06_class_restricted.py`, `e07_key_material.py`, `e08_second_order.py`, `e09_controls.py`, `e10_oracle_guard_census.py` (10 probes)
- `REPORT.md`, `CONTINUE.md`, `BATCH_LOG.md` (updated), `INVESTIGATION_PROGRAM.md` §5 register row (CI still pending)
- `results/` — empty until CI runs

## CI verdict — Batch 005 (run 46357801565, SUCCESS in 66s; fix round for E10 below)

All steps green. E01–E09 executed in full; every control passed.

- E01: 14 subsequences byte-exact; statistic reproduction asserted (414.9998/350.7997).
- E02: 28 streams, 58 materials, 232 comparisons, gate passes 0, **hits 0**.
- E03: 112 Bifid outputs, 480 comparisons, gate passes 0, **hits 0**.
- E04: 126 word checks — exact 0, anagram 0, subset 0; gate passes 0.
- E05: 8 streams, 6 gate checks, 44 comparisons, **hits 0**.
- E06: replaced-marker stream (256/211 chars), 20 gates, 80 comparisons, gate passes 0, **hits 0**.
- E07: **504 attempts**, 2 padding-valid (chance), gate passes 0, **hits 0**; causality control exact.
- **E08: RESIDUAL SIGNAL in classes-only (both objects)** — primary p: full256 0.0080, after_Z 0.0040 (threshold 0.008333); cols-only and intersection show NO residual (p 0.059/0.063, 0.0091/0.0285). Deeper LOO localisation (Bonferroni-passed, controls clean): **mod-32 residue 25** (full256, Δ30.6, p 0.0004; after_Z, Δ22.8, p 0.0012), **mod-32 residue 22** (after_Z, Δ44.8, p 0.0002), **mod-64 residue 54** (after_Z, Δ16.3, p 0.0004). Residues 25 ⊂ column 9 every other row; 22/54 ≡ column 6 mod 16. Position counts are tiny (2–4) — recorded as a second-order localisation, not a decoding.
- E09: all controls pass (planted 12-letter extraction exact; negatives fail).
- E10 (first run): guard FAIL + census INCOMPLETE — **both defects in E10 itself**, root-caused: (1) new V7 pattern recognised only the literal `oracle_verified.` prefix and flagged the probes' standard `ORACLE.` module-alias calls (all properly routed through the oracle; the same pattern D10's guard accepted in Batches 002–004); (2) the generic declared-vs-executed check treated design constants (objects=2, directions=2) and descriptive strings as execution counters. Pinned checks all matched (E02 28, E03 112, E07 504). Fix round: V7 recognises oracle aliases (+ alias must-pass self-test); census adopts D10 discipline (only keys carried by both objects are compared). No E01–E09 result is affected.

## Fix-round verdict — Batch 005 CLOSED

Run `46358969878` **SUCCESS** (63s): **E10 guard = PASS, census = COMPLETE**, self-tests pass (incl. the new oracle-alias must-pass snippet). All E01–E09 results stand as reported above. **Batch 005 is CLOSED, all-verified.** It is not promoted to a wave: the readings produced no plaintext and no hit — but E08's deeper localisation (residues 25/22 mod 32, 54 mod 64) is a CI-verified structural fact that routes Batch 006 (077 CONTINUE Branch 3).
