"""D03 (Batch 004 / Experiment 076) — order-signal localisation by source span.

Applies the SAME conditional row statistic as experiment 072
(experiments/072-prime-bit-selector-2026-10-14/order_audit.py) to exactly
eight pre-registered spans of even256, each with a within-span conditional
permutation null (10,000 permutations, seeded 20261129). No other spans are
computed; there is no scanning of any kind.

Statistic generalisation to a subsequence (decision, recorded in agents/D03.md):
  Each span letter keeps its ORIGINAL even256 position (indices are never
  reset). The grouping is exactly 072's: group = original_position // 16
  (the fixed 16-column layout; 072's "original_rows"). The statistic is 072's
  table/prepare/score code path applied to the span's (value, group) pairs
  only; prepare() drops empty rows/columns exactly as in 072. The null
  shuffles the span's letters among the span's own positions only (span
  letter bag and span positions fixed). For the selB/selC/selD/selE spans
  every letter shares one aligned selector class, so the within-span shuffle
  coincides with 072's within-selector-class conditional shuffle restricted
  to the span; for the other spans it is the within-span analogue of that
  conditional null (conditioning set = span membership + span letter bag).

Statistic implementation provenance:
  table(), prepare(), score() and the validate() fixture are COPIED VERBATIM
  from experiments/072-prime-bit-selector-2026-10-14/order_audit.py
  (attribution: experiment 072, order_audit.py). Copying was chosen over
  import-by-path because order_audit.py imports the experiment-070 probe
  module at top level; the copied functions are byte-identical to 072's.

Source-position mapping (reconstructed exactly as 072 builds even256):
  order_audit.py obtains payload/selector/keep from inputs() of
  experiments/070-binary-partitions-2026-10-13/probe.py:
    page    = raw/web/live/salphaseion/response.bin
    compact = first <textarea> contents, whitespace removed
    lead    = compact[:91].upper();  tail = compact[195:765].upper()  (TAIL570)
    square  = Bifid square from first occurrences of lead
    decoded = Bifid whole-period decode of tail        (570 chars)
    keep    = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = decoded[2*i+1] for i in keep   (even256, the "even" rail)
    selector= decoded[2*i]   for i in keep   (aligned B/C/D/E selector)
  The Bifid square/decode/encode functions below are copied verbatim from
  experiments/069-prime-balance-2026-10-13/bifid_audit.py.
  An even256 letter's SOURCE POSITION is its position in the 570-char
  decoded stream, 2*keep[p]+1, which shares TAIL570's 570-length index
  space (indices are never reset). Span membership for the TAIL spans is
  therefore: 49 <= 2*keep[p]+1 < 285, resp. 334 <= 2*keep[p]+1 < 570
  (zero-based half-open, as in experiment 071's source_probe.py, whose
  identity encode(decoded[98:]) == TAIL[49:285] + TAIL[334:570] is
  re-verified here as a control).

Exit 0 always: results (including any error) are recorded in the JSON
report; nothing is asserted to the process exit code.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import traceback

import numpy as np
try:
    from scipy.stats import chi2_contingency
except ImportError:
    # Coordinator edit (Batch 004 synthesis): scipy is NOT a CI dependency
    # (verified against pyproject.toml / ci.yml by D02), so the import must
    # be optional; the SciPy cross-checks below are skipped when it is
    # absent and the 072 known-answer fixture asserts (8.0 / 32.0) still
    # guard the copied statistic on every run.
    chi2_contingency = None

HERE = Path(__file__).resolve().parent
EXP076 = HERE.parent
ROOT = HERE.parents[2]
REPORT_PATH = EXP076 / "results" / "d03_span_localisation_report.json"

SEED = 20261129
CONTROL_SEED = 20261130
PERMUTATIONS = 10_000
N_SPANS = 8
BONFERRONI_ALPHA = 0.05 / N_SPANS
PAYLOAD_SHA256 = "1740b55ba5d224e86f61054bacd7caf90a8cf2c4418535c67d092903c4509f35"


# ---------------------------------------------------------------------------
# COPIED VERBATIM from experiments/072-.../order_audit.py: table/prepare/score
# ---------------------------------------------------------------------------
def table(values: np.ndarray, groups: np.ndarray, classes: int) -> np.ndarray:
    return np.bincount(groups*classes + values, minlength=(int(groups.max())+1)*classes).reshape(-1,classes)


def prepare(values: np.ndarray, groups: np.ndarray, classes: int) -> tuple[np.ndarray,np.ndarray,np.ndarray]:
    # Remove absent groups/symbols before testing; row sizes need not be equal.
    tab = table(values,groups,classes)
    rows, cols = tab.sum(1)>0, tab.sum(0)>0
    compact = tab[rows][:,cols]
    expected = compact.sum(1)[:,None] * compact.sum(0)[None,:] / compact.sum()
    return expected,rows,cols


def score(values: np.ndarray, groups: np.ndarray, classes: int,
          prepared: tuple[np.ndarray,np.ndarray,np.ndarray]) -> float:
    expected,rows,cols = prepared
    actual = table(values,groups,classes)[rows][:,cols]
    return float(((actual-expected)**2/expected).sum())


def validate() -> dict:
    # COPIED VERBATIM from experiments/072-.../order_audit.py (validate body;
    # its RNG seed is 072's SEED = 20261014, kept unchanged here).
    values = np.array([0]*12 + [1]*4 + [0]*4 + [1]*12)
    groups = np.array([0]*16+[1]*16)
    prep=prepare(values,groups,2)
    statistic=score(values,groups,2,prep)
    assert statistic == 8.0
    if chi2_contingency is not None:
        assert statistic == chi2_contingency(table(values,groups,2),correction=False)[0]
    # A stronger planted ordering goes through the same production path.
    plant = np.array([0]*16+[1]*16)
    prep=prepare(plant,groups,2)
    observed=score(plant,groups,2,prep)
    assert observed == 32.0
    rng=np.random.default_rng(20261014)
    exceed=sum(score(rng.permutation(plant),groups,2,prep)>=observed for _ in range(1000))
    assert exceed == 0
    return dict(known_2x2_statistic=statistic,
                scipy_agreement=("PASS" if chi2_contingency is not None
                                 else "UNAVAILABLE (scipy not a CI dependency)"),
                planted_shuffle_exceedances=int(exceed),
                planted_shuffle_trials=1000)


# ---------------------------------------------------------------------------
# COPIED VERBATIM from experiments/069-.../bifid_audit.py: square/decode/encode
# (ALPHABET there is "ABCDEFGHIKLMNOPQRSTUVWXYZ": the 25-letter Bifid alphabet
#  with J omitted, as constructed by that module.)
# ---------------------------------------------------------------------------
BIFID_ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"


def square(key: str) -> str:
    return key + "".join(c for c in BIFID_ALPHABET if c not in key)


def decode(text: str, sq: str) -> str:
    # Independent expression of the whole-period coordinate split: put the
    # source's successive row/column coordinates in one vector and bisect it.
    coordinates = [v for c in text for v in divmod(sq.index(c), 5)]
    n = len(text)
    return "".join(sq[5 * r + c] for r, c in zip(coordinates[:n], coordinates[n:]))


def encode(text: str, sq: str) -> str:
    rows, cols = zip(*(divmod(sq.index(c), 5) for c in text))
    coordinates = rows + cols
    return "".join(sq[5 * coordinates[i] + coordinates[i + 1]]
                   for i in range(0, len(coordinates), 2))


def build_even256() -> dict:
    """Reconstruct payload/selector/keep exactly as 072's inputs() does."""
    page = (ROOT / "raw/web/live/salphaseion/response.bin").read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    sq = square(key)
    decoded = decode(tail, sq)
    assert encode(decoded, sq) == tail and decoded.startswith("BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    assert len(payload) == 256 and len(set(payload)) == 23
    assert hashlib.sha256(payload.encode()).hexdigest() == PAYLOAD_SHA256
    # Cross-check payload/selector against 072's saved order_report.json.
    saved = json.loads((ROOT / "experiments/072-prime-bit-selector-2026-10-14"
                        / "order_report.json").read_text())
    assert saved["payload"] == payload and saved["selector"] == selector
    # Experiment 071 source-span identity grounding the TAIL span indices.
    assert encode(decoded[98:], sq) == tail[49:285] + tail[334:570]
    return dict(page=page, compact=compact, tail=tail, square=sq,
                decoded=decoded, keep=keep, payload=payload, selector=selector)


def span_masks(data: dict) -> list[dict]:
    """The eight pre-registered spans, in declared order. Nothing else."""
    selector = data["selector"]
    keep = data["keep"]
    source_pos = np.array([2 * i + 1 for i in keep])  # decoded-stream position
    masks = []
    for symbol in "BCDE":
        masks.append(dict(
            name=f"sel{symbol}",
            definition=(f"even256 letters whose aligned selector symbol is "
                        f"{symbol} (order preserved)"),
            mask=np.array([c == symbol for c in selector]),
        ))
    masks.append(dict(
        name="first_half",
        definition="even256 positions 0-127 (original indices, never reset)",
        mask=np.arange(256) < 128,
    ))
    masks.append(dict(
        name="second_half",
        definition="even256 positions 128-255 (original indices, never reset)",
        mask=np.arange(256) >= 128,
    ))
    masks.append(dict(
        name="span_49_285",
        definition=("even256 letters whose source position (decoded-stream "
                    "position 2*keep+1, TAIL570 index space) lies in "
                    "TAIL[49:285], zero-based half-open"),
        mask=(source_pos >= 49) & (source_pos < 285),
    ))
    masks.append(dict(
        name="span_334_570",
        definition=("even256 letters whose source position (decoded-stream "
                    "position 2*keep+1, TAIL570 index space) lies in "
                    "TAIL[334:570], zero-based half-open"),
        mask=(source_pos >= 334) & (source_pos < 570),
    ))
    assert len(masks) == N_SPANS
    return masks


def span_statistic(values: np.ndarray, positions: np.ndarray,
                   classes: int) -> float:
    """072 row statistic for one span: groups = original position // 16."""
    groups = positions // 16
    return score(values, groups, classes, prepare(values, groups, classes))


def run_span(values_all: np.ndarray, mask: np.ndarray, seed: int,
             classes: int) -> dict:
    """Observed statistic + within-span conditional permutation null."""
    positions = np.flatnonzero(mask)
    v = values_all[mask]
    groups = positions // 16
    prepared = prepare(v, groups, classes)
    observed = score(v, groups, classes, prepared)
    # Cross-check the observed statistic against SciPy, as 072 does, when
    # SciPy is available (it is not a CI dependency — coordinator edit).
    scipy_stat = None
    if chi2_contingency is not None:
        actual = table(v, groups, classes)
        actual = actual[actual.sum(1) > 0][:, actual.sum(0) > 0]
        scipy_stat = float(chi2_contingency(actual, correction=False)[0])
        assert np.isclose(observed, scipy_stat)
    rng = np.random.default_rng(seed)
    exceed = 0
    total = 0.0
    total_sq = 0.0
    for _ in range(PERMUTATIONS):
        shuffled = rng.permutation(v)  # shuffle within span only
        statistic = score(shuffled, groups, classes, prepared)
        exceed += statistic >= observed - 1e-10
        total += statistic
        total_sq += statistic * statistic
    mean = total / PERMUTATIONS
    sd = float(np.sqrt(max(0.0, total_sq / PERMUTATIONS - mean * mean)))
    p_value = (exceed + 1) / (PERMUTATIONS + 1)
    return dict(
        length=int(len(v)),
        payload_positions=positions.tolist(),
        statistic=float(observed),
        scipy_statistic=scipy_stat,
        null_mean=float(mean),
        null_sd=sd,
        exceedances=int(exceed),
        permutations=PERMUTATIONS,
        p_value=float(p_value),
        z_score=(float((observed - mean) / sd) if sd > 0 else None),
        bonferroni_alpha=BONFERRONI_ALPHA,
        significant_bonferroni=bool(p_value < BONFERRONI_ALPHA),
    )


def positive_control(values_shape: int, masks: list[dict],
                     classes: int) -> dict:
    """Synthetic payload with order planted in exactly one span.

    Base letters are seeded-random ranks. For payload positions in the
    span_334_570 analogue (the same positional mask as the real span), the
    letter rank is set to the letter's original row (position // 16), a
    maximal row association inside that span only. The identical procedure
    (same statistic, same 10,000-permutation within-span null, same span
    masks) is then applied. Localisation passes iff the planted span is
    Bonferroni-significant AND carries the largest z-score of all 8 spans.
    """
    rng = np.random.default_rng(CONTROL_SEED)
    synth = rng.integers(0, classes, size=values_shape)
    planted_name = "span_334_570"
    planted_mask = next(m["mask"] for m in masks if m["name"] == planted_name)
    planted_positions = np.flatnonzero(planted_mask)
    synth = synth.copy()
    synth[planted_mask] = (planted_positions // 16) % classes
    records = []
    for index, m in enumerate(masks):
        rec = run_span(synth, m["mask"], SEED + 1000 + index, classes)
        records.append(dict(name=m["name"], statistic=rec["statistic"],
                            p_value=rec["p_value"], z_score=rec["z_score"],
                            significant_bonferroni=rec["significant_bonferroni"]))
    planted = next(r for r in records if r["name"] == planted_name)
    best = max(records, key=lambda r: (r["z_score"] is not None, r["z_score"]))
    localised = bool(planted["significant_bonferroni"]
                     and best["name"] == planted_name)
    return dict(
        planted_span=planted_name,
        planted_span_p_value=planted["p_value"],
        planted_span_z_score=planted["z_score"],
        largest_z_span=best["name"],
        unique_significant_span=(
            [r["name"] for r in records if r["significant_bonferroni"]]
            if sum(r["significant_bonferroni"] for r in records) == 1 else None),
        spans=records,
        localised_to_planted_span=localised,
    )


def main() -> None:
    report: dict = dict(
        agent="D03",
        experiment="076-order-signal-2026-11-29",
        script="experiments/076-order-signal-2026-11-29/scripts/d03_span_localisation.py",
        created_utc=datetime.now(timezone.utc).isoformat(),
        summary="",
        declared_counts={"spans": N_SPANS,
                         "permutations_per_span": PERMUTATIONS},
        executed_counts={"spans": 0, "permutations_per_span": 0},
        controls={},
        hits=[],
        spans=[],
        signal_carrying_spans=[],
        seed=SEED,
        bonferroni_alpha=BONFERRONI_ALPHA,
        statistic_provenance=(
            "table/prepare/score copied verbatim from experiments/"
            "072-prime-bit-selector-2026-10-14/order_audit.py; grouping = "
            "original even256 position // 16 (072 original_rows); span "
            "statistic = same code path on the span's letters with original "
            "positions retained; null = within-span shuffle only."),
        source_mapping=(
            "payload/selector/keep rebuilt exactly as 072 inputs(): Bifid "
            "whole-period decode of TAIL570; keep = even-rail pair indices "
            "with I/O removed; a letter's source position is its decoded-"
            "stream position 2*keep+1 in TAIL570's 570-length index space."),
    )
    try:
        controls = validate()
        data = build_even256()
        controls["payload_sha256_check"] = "PASS"
        controls["selector_payload_match_072_order_report"] = "PASS"
        controls["tail_source_span_identity_071"] = "PASS"
        payload, selector = data["payload"], data["selector"]
        alphabet = "".join(sorted(set(payload)))
        classes = len(alphabet)
        values_all = np.array([alphabet.index(c) for c in payload])
        masks = span_masks(data)
        span_records = []
        for index, m in enumerate(masks):
            rec = run_span(values_all, m["mask"], SEED + index, classes)
            rec = dict(name=m["name"], definition=m["definition"], **rec)
            span_records.append(rec)
            print(json.dumps(dict(span=m["name"], length=rec["length"],
                                  statistic=rec["statistic"],
                                  p_value=rec["p_value"])), flush=True)
        report["spans"] = span_records
        report["executed_counts"] = {
            "spans": len(span_records),
            "permutations_per_span": PERMUTATIONS,
        }
        report["signal_carrying_spans"] = [
            r["name"] for r in span_records if r["significant_bonferroni"]]
        control = positive_control(len(payload), masks, classes)
        controls["positive_control"] = control
        controls["all_pass"] = bool(
            controls.get("scipy_agreement") in (
                "PASS", "UNAVAILABLE (scipy not a CI dependency)")
            and control["localised_to_planted_span"])
        report["controls"] = controls
        report["summary"] = (
            f"8 pre-registered spans tested with the 072 conditional row "
            f"statistic (within-span permutation null, {PERMUTATIONS} per "
            f"span, seed {SEED}); Bonferroni alpha {BONFERRONI_ALPHA}; "
            f"signal-carrying spans: {report['signal_carrying_spans']}; "
            f"positive control localised to planted span: "
            f"{control['localised_to_planted_span']}.")
    except Exception:
        report["error"] = traceback.format_exc()
        report["controls"] = dict(all_pass=False)
        report["summary"] = "Execution error recorded; see 'error' field."
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(dict(agent="D03",
                          spans_executed=report["executed_counts"]["spans"],
                          signal_carrying_spans=report["signal_carrying_spans"],
                          controls_all_pass=report["controls"].get("all_pass"))))


if __name__ == "__main__":
    main()
    sys.exit(0)
