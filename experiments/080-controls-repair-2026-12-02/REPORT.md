# Report — Batch 008 / Experiment 080: Branch 6 Repair (Plants, Instruments, Gated Re-runs)

Date: 2026-12-02 · Status: **WRITTEN, AWAITING CI** · Puzzle: **NOT SOLVED**
Agents: **10 / 10 actually ran** (H01–H10, parallel batch) · Local execution: **none** (all probes are CI-only) · This batch is **not** called a wave.

Basis: Batch 007 (079) remains **OPEN**. Its CI run 46362634775 failed on G09's P2 positive control, making every Batch 007 reading **inconclusive, not negative**. The diagnosis (read from that run's artifact before this batch opened, and audited by H01 below): G09's plant was **distributed** — the 128 largest letters ascending across all 8 odd rows — so row-LOO flagged **all 16 rows** (even rows Δ90–106) while both negative controls flagged none. Row-LOO localises only *concentrated* structure; the P2 assertion was unsatisfiable for that plant shape. This batch repairs the plants, reviews the G06 instrument, and re-runs the gated families under repaired controls. `oracle_verified.py` (074) remains the only permitted derivation path.

## 1. Per-agent summary

| Agent | Assignment | Probe script | Declared scope | One-line finding (pre-CI) |
|---|---|---|---|---|
| H01 | Diagnosis audit | `h01_diagnosis_audit.py` | 6 claim groups (a)–(f) re-checked against the committed 079 reports at 1e-6 relative tolerance | All six claims reproduce exactly on inspection: planted stat 1553.9087 vs real 414.9998 (×3.74); 16/16 plant rows flagged (even Δ81.36–129.31, odd Δ70.12–314.62) vs 0.05 expected false positives; N1/N2 flagged 0 rows/0 streams; P1 passed; C1 fast/exact diff 4.5e-13; real payload's carrying rows only {(full256,12),(after_Z,7),(after_Z,12)}, max Δ59.40. Expected CI verdict: **PLANT_DESIGN_DEFECT** (the probe re-derives it in CI; any claim failure flips it to DIAGNOSIS_NOT_REPRODUCED). |
| H02 | G09 repair I — concentrated plant | `h02_concentrated_plant.py` | Planted rows **{5, 9}** (pinned `planted_rows=2`), 32 planted positions, seed 20261210 | Binding pre-registration in H02.md: rows 5 then 9 receive `sorted(bag)[224:256]` ascending; all other 224 positions homogeneous from the same base shuffle (stable slice removal). Assertion P2′: row-LOO carrying rows == {5,9} **exactly** (α=0.003125, 10k perms); P1′ expectation recorded (odd stream flagged, even clean); N1/N2 localise nowhere; C0/C1/C2 as G09. Full 16-row delta table recorded top-level for H04. |
| H03 | G09 repair II — cell-shaped plant | `h03_cell_plant.py` | **64-cell census** (pinned `census_cells=64`), 8 cell positions, seed 20261210 | Only col 9 × odd rows (positions 25,57,89,121,153,185,217,249) receives the 8 largest letters ascending. Assertion A1: the F02-pattern census (16 cols × 2 parities × 2 objects, α=0.05/64) flags exactly {(9, odd)}; N1/N2 through the same census flag 0 cells. Row-LOO on this plant is **recorded, not asserted** — the pre-registered expectation is diffuse, documenting the instrument's limit. Named risk: the after_Z (9, odd) cell holds only the mask-surviving subset of the 8 positions. |
| H04 | Delta-profile shape analysis | `h04_profile_shape.py` | 4 profiles (real, distributed, concentrated, cell) × 4 metrics | Pre-registered rule (H04.md, fixed numerically): a shape MATCHes iff (a) its Pearson r against the real 16-delta vector is strictly highest of the three plants, (b) \|carrying count − 1\| ≤ 1, (c) \|max-row share − 0.1077\| ≤ 0.05. Real + distributed profiles read from committed 079 reports; concentrated + cell plants built in-script per H02/H03 specs (seed 20261210) and censused in-CI. Scale caveat recorded: comparison is on normalised shape, not magnitude (plant stat 1553.9 vs real 415.0). Overall output: `shape_verdict` ∈ {CONCENTRATED, CELL, DISTRIBUTED, NONE}. |
| H05 | G06 re-run, contrast instrument | `h05_contrast_loo.py` | 2 objects, 30 rows, 10,000 perms/object, seed 20261210 | Reports **both** criteria on the real payload: (A) G06's per-row Bonferroni + `expectation_confirmed` exactly as G06 defined it (re-evaluated under the new seed's stream); (B) the pre-registered CONTRAST — D = odd-row delta sum − even-row delta sum over the same permutation stream, one-sided p (odd dominance) with support iff p < 0.025 per object (0.05/2 family note), two-sided p also recorded. Calibration: shuffled payload must show contrast p ≥ 0.025 and 0 carrying rows, else claims suppressed (G06 pattern). Context: G06's D was −19.856 (full256) / +26.836 (after_Z) — the contrast now tests whether either is significant. |
| H06 | G07 re-run — cell readings | `h06_cell_readings.py` | 4 sets (S1=8, S2=25, S3=3, S4=33), 8 streams, 72 word checks, 16 oracle material evaluations, ≤64 comparisons | G07 battery verbatim (A09 score recorded only — all sets < 128 chars, no gate verdicts) plus the batch's new set **S4 = joint interleave** and a new planted cell-set control (synthetic sets of the same sizes on the real positions carrying planted readable content; six recovery criteria). Extraction hard-asserted against the F02/F03 census reports in-script. Any exact prize match in `hits[]` is the acceptance gate (CONTINUE Branch 1). |
| H07 | Cell key material | `h07_cell_key_material.py` | **144 attempts** (pinned `counts.attempts=144`) = 4 subsequences × 3 forms × 6 C03 blobs × 2 EVP digests | E07 pattern copied exactly (blob pins by size/sha256/salt; forms ASCII / sha256-hex / A1Z26; EVP md5+sha256; C04 gate). Controls run first, exit 1 on failure: F02/F03 size cross-check, phase2/causality known decrypt exact (648 B, sha256 e2f9dd65…593a), planted round-trip under S1 material. Gate passes recorded by plaintext sha256 + length only; `oracle_checks=0` (E07 discipline). |
| H08 | Even-stream anatomy | `h08_even_stream_anatomy.py` | 3 families, 28 units, 10,000 perms, seed 20261210 | Localises the full256 even stream's G01 signal (p = 0.00630) inside the stream: Family A columns (16 × 8 pos, α=0.003125), Family B selector classes (B=23, C=38, D=35, E=32; α=0.0125), Family C even rows (8 × 16 pos, α=0.00625) — D04-pattern LOO of the stream's own statistic. Controls: stream identity asserted against G01's census (size 128, sha256 5526669f…caf77de6, statistic 193.9076923076923 reproduced), fast/exact <1e-8, shuffled-stream calibration must yield zero carrying units in every family else claims suppressed. No unit is degenerate (≤2 pos) by construction. |
| H09 | Meta-controls | `h09_meta_controls.py` | 5 payloads, 100,000 permutations, 10 asserted + 5 recorded (plant × instrument) pairs | Every instrument must pass on every plant shape it claims to measure. ASSERTED: PLANT-C × row-LOO (rows == {5,9}), PLANT-C × contrast (p<0.025), PLANT-X × contrast (p<0.025), PLANT-X × cell census (cells == {(9,odd)}), negatives N1/N2 × all three instruments clean. RECORDED-only: PLANT-C × cell census, PLANT-X × row-LOO (expected diffuse — the known limit), PLANT-D (079 distributed) × all three. Plus fixture/C0/C1/C2. `all_pass` folds asserted pairs + negatives + machinery controls only. |
| H10 | Oracle guard + census | `h10_oracle_guard_census.py` | Guard V1–V7 over all 080 scripts; census over H01–H09 reports | G10 adapted with **both load-bearing fixes diff-verified intact**: (1) V7 oracle-alias routing (`_oracle_aliases` + alias must-pass self-test); (2) D10-discipline census (equality only for keys carried by both declared/executed). scipy/base58/coincurve bans retained; self-exclusion by resolved path; exit 0 always. Pins: H01 `claims` = 6 (candidates claims_checked/claims/n_claims — H01 declares the key `claims`, in-candidates), H02 `planted_rows` = 2, H03 `census_cells` = 64, H07 `attempts` = 144; plus an H01 verdict-presence check. **Phase 2 only.** |

## 2. Headline questions CI will answer

1. **H01's diagnosis verdict:** PLANT_DESIGN_DEFECT (expected) confirms the failure was the plant, not the machinery — the precondition for trusting every re-run below. DIAGNOSIS_NOT_REPRODUCED would void the batch's premise (CONTINUE Branch 6).
2. **Do the repaired controls pass?** H02 P2′ (carrying rows == {5,9} exactly), H03 A1 (census flags exactly {(9, odd)}), H09's asserted pass matrix (10 pairs + negatives). If all pass, the G06/G07 instruments are validated and **Batch 007's questions receive valid verdicts from H05/H06** — Batch 007 can then close (see CONTINUE Branch 2).
3. **Any prize hit or gate pass?** H06 `hits[]` over ≤64 comparisons; H07 gate passes among 144 attempts (a padding-valid + gate-passing attempt is a candidate new instruction → Branch 1/2 handling). All other probes declare `hits=[]` by construction.
4. **H05's two criteria on the real payload:** does the contrast (criterion B) support odd-row dominance in either object where G06's per-row criterion (A) could not decide? G06's raw D values (−19.856 full256, +26.836 after_Z) get p-values for the first time.
5. **H04's shape verdict:** which plant shape — concentrated, cell, distributed, or NONE — matches the real payload's row-delta profile under the pre-registered rule? This is the batch's structural headline: it names the *shape* of the real structure and routes Batch 009's decoder.
6. **H08's localisation:** which columns/classes/rows inside the even stream carry its p = 0.00630 — a second, independent structural thread if it localises to non-degenerate units with calibration clean.
7. **Integrity:** H10 guard PASS + census COMPLETE (pins 6 / 2 / 64 / 144) in Phase 2.

**Promising discovery: none yet — awaiting CI.** Nothing pre-CI meets the program gate; no reading has been executed anywhere.

## 3. Cross-agent reconciliation notes (read the CI JSONs with these in mind)

- **S4 interleave — H06 and H07 agree exactly.** Both define S4 as the position-order *multiset* merge of S1+S2: (original-index, letter) pairs merged sorted by original index; a shared index contributes its letter twice (S1's entry first); len(S4) = 8 + 25 = 33; bag = Counter(S1) + Counter(S2). H06 additionally asserts the bag identity in-script. There is one S4 in this batch, not two.
- **Plant constructions are aligned across H02/H03/H04/H09.** All four build plants the same way: base = real full256 bag shuffled by `default_rng(20261210).permutation`, real aligned selector preserved, planted slice removed stably, remaining letters filled into non-planted positions in base-shuffle order. H04's and H09's `build_plant` share this discipline, so their concentrated/cell payloads are the same constructions H02/H03 test (any residual divergence would be in fill order — all four document stable-removal base-shuffle order, and each probe's construction-integrity control asserts bag + slice placement in-CI).
- **Permutation-stream seeds differ by design; observed deltas do not depend on them.** H02/H03/H09 use stream seed 20261210; H04 uses the G09-pattern stream seed 20261201 for its censuses; H05 uses 20261210. LOO deltas are exact quantities (seed-independent); only p-values and carrying counts use the stream. H04's carrying-count metric therefore comes from its own stream — recorded in its report; the shape rule's tolerance (±1 row) absorbs stream-level jitter.
- **H03's census is 64 cells across both objects; H09's cell census (I3) is 32 cells on full256 only**, run at α = 0.05/64 (conservative for 32 cells — stricter, not a loosening). They are different instruments over different scopes; do not compare their cell counts directly. H10's `census_cells=64` pin applies to H03 only.
- **H03's A1 exactness spans both objects.** The planted cell exists in full256 by construction; in after_Z the (9, odd) cell holds only the ≥49-mask-surviving subset of the 8 planted positions. A1 asserts the flagged (column, parity) *pair set* == {(9, odd)} across the family — a second flagged pair anywhere fails it by design.
- **H05 criterion A is a re-evaluation, not a reproduction.** G06 ran seed 20261201; H05 runs seed 20261210, so criterion A's per-row p-values are fresh draws of the same criterion, and `expectation_confirmed` could in principle differ from G06's on stream jitter alone. The criterion B contrast is the batch's primary new evidence; read A as corroboration.
- **H01's pin resolves on the candidate `claims`.** H01 declares `claims: 6` in declared_counts and `claims: len(claims)` in executed_counts — inside H10's candidate list, so the pin can match. H10 additionally requires a non-empty verdict field in H01's report (present by construction).
- **Gate-grade scope remains narrow.** H06's sets are all < 128 chars: A09 scores are recorded only, no gate verdicts (077 §3 rule). The only acceptance-grade outcomes in this batch are an exact prize hit (H06) or a C04 gate pass (H07). H02–H05, H08, H09 are statistics/controls probes with `hits=[]` by construction.
- **Permutation load.** H09 alone runs 100,000 permutations; H02/H03/H05/H08 add ~40,000+ each plus their censuses, on top of the 073–079 set. Phase 1 will be the longest yet; that is expected, not a hang.

## 4. Promising discovery?

**None yet — awaiting CI.** The batch converts only on a CI-verified prize hit or a control-verified sustained structured plaintext (program §5). Its expected product is methodological: a confirmed diagnosis (H01), validated instruments (H02/H03/H09), and the first *valid* verdicts on Batch 007's questions (H05/H06/H07), plus two structural threads (H04 shape, H08 even-stream anatomy). CI-attention order: (1) H01 verdict; (2) H02/H03/H09 `controls.all_pass`; (3) H06 `hits[]`, H07 gate passes; (4) H05 criterion B per object; (5) H04 `shape_verdict`; (6) H08 carrying units + calibration; (7) H10 guard/census.

## 5. What CI must verify — and the ci.yml status

**ci.yml: NO CHANGE NEEDED — already applied by the parent and verified line-by-line by the coordinator.** The workflow already contains exactly the required wiring: (1) Phase 1 loop `for probe in experiments/080-*/scripts/*.py` skipping `h10_oracle_guard_census.py`, in the same background + wait pattern as 074–079; (2) Phase 2 step named `Run census phase 2 (074 B10, then 075 C10, then 076 D10, then 077 E10, then 078 F10, then 079 G10, then 080 H10)` running `h10_oracle_guard_census.py` after the G10 line; (3) artifact named `experiment-073-074-075-076-077-078-079-080-results` including `experiments/080-*/results/*.json`.

CI checklist for the parent: repo tests pass; A10 + B10/C10/D10/E10/F10/G10 still green; H01 verdict + all claims reproduced; H02 P2′ exact set {5,9} + negatives clean; H03 A1 exact pair {(9, odd)} + negatives clean (read the recorded row-LOO table as documentation, not failure); H04 four profiles + per-shape verdicts + `shape_verdict`; H05 both criteria per object + calibration not suppressed; H06 set-size asserts (8/25/3/33) + planted controls + hits; H07 controls first (exit 1 voids all 144), then padding-valid count + gate passes; H08 G01-anchor reproduction (sha256/statistic) + calibration zero-carrying + family tables; H09 asserted matrix all-pass (recorded pairs read as documentation); H10 guard PASS + census COMPLETE in Phase 2 (pins: H01 claims 6, H02 planted_rows 2, H03 census_cells 64, H07 attempts 144). Any exact prize match = report only the fact + form + address + serialization.

## 6. Files produced by this batch

- `agents/H01.md` … `agents/H10.md` (10 files)
- `scripts/`: `h01_diagnosis_audit.py`, `h02_concentrated_plant.py`, `h03_cell_plant.py`, `h04_profile_shape.py`, `h05_contrast_loo.py`, `h06_cell_readings.py`, `h07_cell_key_material.py`, `h08_even_stream_anatomy.py`, `h09_meta_controls.py`, `h10_oracle_guard_census.py` (10 probes)
- `REPORT.md`, `CONTINUE.md`, `BATCH_LOG.md` (updated), `INVESTIGATION_PROGRAM.md` §5 register row (CI still pending)
- `results/` — empty until CI runs

## CI verdict — run 46833052026 FAILURE (code bug) + fix round

Phase 1 failed on a SyntaxError in h09_meta_controls.py (line 697ff:
`pass=` used as a dict kwarg name — the same defect that killed Batch
004's D02). H09 never ran; H10 census INCOMPLETE (8/9). What ran:
H01 PLANT_DESIGN_DEFECT confirmed (6/6); H02 all_pass=True (concentrated
plant repair works); H03 all_pass=False (planted cell elevated Δ24.31/
p=0.0029 but below the 64-cell Bonferroni α; N1 flagged one floor-p
cell); H04 shape verdict NONE; H05 contrast NOT supported; H06/H07
hits 0; H08 even-stream carrying units class_D + row_8.

**Fix round (user-approved 2026-12-06):** (1) ALL scripts grepped for
keyword kwargs — the only occurrences were H09's ten `pass=` kwargs,
renamed to `passed=` (D02 precedent); every script in experiments/
parse-checked clean (ast.parse only, no execution). (2) H03 amended
per agents/H03.md (binding, recorded before the run): plant becomes a
TRANSPLANT of the real cell letters; A1/N1/N2 assertions unchanged;
N1b second shuffle added recorded-only. No threshold loosened.

## Fix-round verdict — run 47633418820 FAILURE (results stand; batch CLOSED)

H09 now ran (asserted pairs 8/10). H10 guard PASS; census INCOMPLETE
by its own rule (it requires every all_pass=True) — reports 9/9, all
pins matched; the incompleteness records RESULTS, plus one H04
declared/executed paperwork mismatch (shape verdict unaffected,
controls_pass=True).

**Instrument map established by this batch (the batch's real output):**
- Row-LOO + contrast: VALIDATED (H02 concentrated plant all_pass;
  H09 plant-C pairs pass; all negatives clean, incl. N1b = 0 cells —
  the earlier N1 floor-p flag did not reproduce).
- Cell census (F02 pattern): **NOT VALIDATED.** It recovered neither
  the largest-letters plant (p=0.0029 vs α=0.00078) nor a TRANSPLANT
  of the real cell's own letters (Δ fell 30.96 → 10.66, p=0.061 in a
  homogeneous background). Consequence: F02/F03's cell-level flags
  (col 9 × odd; D × odd) are DOWNGRADED — not established as
  concentrated structure; the LOO delta of a cell is context-dependent
  (the background's own order contributes). Column/class-level D04
  localisation (16-position units, own planted controls passed) is
  NOT downgraded.
- H04 shape NONE stands; H05 contrast NOT supported stands.

**Batch 007 closes with the re-run verdicts:** odd-row stream framing
NOT supported (H05); cell readings + key material hits 0 under valid
controls (H06/H07). Batch 008 CLOSED. Route: 080 CONTINUE Branch 8 —
the subset/localisation branch is exhausted; Batch 009 takes the
order itself as the carrier (081).
