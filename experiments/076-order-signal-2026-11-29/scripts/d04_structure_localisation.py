"""D04 (Batch 004 / Experiment 076): order-signal localisation by structure.

Decomposes 072's conditional ROW statistic for two fixed objects --
full256 and after-Z (211) -- by (a) layout column (original index % 16,
16 columns) and (b) aligned selector class (B/C/D/E, 4 classes). This is
LOCALISATION ONLY: no decoder is proposed, no key material is derived,
no EC math is performed (hits is always []).

Statistic (072, experiments/072-prime-bit-selector-2026-10-14/
order_audit.py): Pearson chi-square over the contingency table
(original row group = original index // 16) x (payload letter),

    score = sum_cells (actual - expected)^2 / expected,
    expected = row_sum * col_sum / total   (072 prepare/score).

STATISTIC SOURCE: order_audit.py is IMPORTED BY FILE PATH
(importlib) and its table/prepare/score are used verbatim for every
observed statistic. If that import ever fails, verbatim copies of
table/prepare/score (copied below with attribution) are used instead,
and the report records which path was taken in "statistic_source".

DECOMPOSITION METHOD -- LEAVE-ONE-OUT, NOT ADDITIVE (stated explicitly):
the statistic IS a chi-square-type sum, but over (row-group x letter)
cells. Every such cell aggregates positions from ALL 16 layout columns
and from ALL 4 selector classes, so no cell belongs to a single layout
column or a single selector class: the statistic is NOT additively
decomposable per layout column / per selector class, and per-column
sums of cell contributions do not exist. The decomposition therefore
uses leave-one-out (LOO) deltas:

    delta_unit = S_full - S_without_unit

where S_without_unit is the same 072 statistic recomputed (own
prepare/score, own expected table) on the object with that unit's
positions removed. A large positive delta means the unit's positions
carry a large share of the row statistic.

NULL MODEL (same conditional model as 072): letters are shuffled only
within their aligned B/C/D/E selector class (selector sequence, the
selector/letter contingency and the letter bag per class are preserved
exactly). Seeded RNG only: seed 20261129 (per-object offset +0/+1),
10,000 permutations per object; the SAME permutation stream yields the
per-column and per-class LOO-delta nulls and the full-statistic null.
Per-unit p = (exceedances + 1) / (permutations + 1), exceedance =
perm_delta >= observed_delta - 1e-10.

Declared families / Bonferroni thresholds (declared up front):
columns: p < 0.05/16 = 0.003125; symbol classes: p < 0.05/4 = 0.0125.
A unit is "signal-carrying" only under its own family's threshold.

Positive control: a synthetic 16x16 object (8-letter alphabet) with
order planted in exactly columns 3 and 11 (letter = row % 8 there;
letter = column % 8, i.e. row-independent, elsewhere) must localise to
exactly those two columns (top-2 LOO deltas AND the only columns under
the column Bonferroni threshold), under the same conditional null
(2,000 permutations, seed 20261129 + 777). Negative control: a fully
row-homogeneous synthetic object must yield no signal-carrying column.

Writes results/d04_structure_localisation_report.json and prints a
one-line summary. Exit 0 always (failures are recorded in the report).
Run only in CI.
"""

from __future__ import annotations

import hashlib
import importlib.util
import re
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/076-...
OUT = EXP_DIR / "results" / "d04_structure_localisation_report.json"
ORDER_AUDIT_PATH = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_audit.py"
)
ORDER_REPORT_PATH = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)

SEED = 20261129
PERMUTATIONS = 10_000
CONTROL_PERMUTATIONS = 2_000
CONTROL_SEED = SEED + 777
N_COLUMNS = 16
N_CLASSES = 4
SELECTOR_SYMBOLS = "BCDE"
OBJECT_NAMES = ("full256", "after_Z")
COL_THRESHOLD = 0.05 / 16
CLASS_THRESHOLD = 0.05 / 4
# 072 order_report.json observed row statistics (reproduction targets).
EXPECTED_OBSERVED = {"full256": 414.9997557997558, "after_Z": 350.7997228465978}

DECLARED_COUNTS = {
    "columns": N_COLUMNS,
    "symbol_classes": N_CLASSES,
    "objects": len(OBJECT_NAMES),
    "permutations_per_unit": PERMUTATIONS,
}

# ---------------------------------------------------------------------------
# 072 statistic: imported by path; verbatim fallback copies with attribution.
# Fallback table/prepare/score below are copied VERBATIM from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py.
# ---------------------------------------------------------------------------


def _table_fb(values: np.ndarray, groups: np.ndarray, classes: int) -> np.ndarray:
    return np.bincount(groups*classes + values, minlength=(int(groups.max())+1)*classes).reshape(-1,classes)


def _prepare_fb(values: np.ndarray, groups: np.ndarray, classes: int) -> tuple[np.ndarray,np.ndarray,np.ndarray]:
    # Remove absent groups/symbols before testing; row sizes need not be equal.
    tab = _table_fb(values,groups,classes)
    rows, cols = tab.sum(1)>0, tab.sum(0)>0
    compact = tab[rows][:,cols]
    expected = compact.sum(1)[:,None] * compact.sum(0)[None,:] / compact.sum()
    return expected,rows,cols


def _score_fb(values: np.ndarray, groups: np.ndarray, classes: int,
              prepared: tuple[np.ndarray,np.ndarray,np.ndarray]) -> float:
    expected,rows,cols = prepared
    actual = _table_fb(values,groups,classes)[rows][:,cols]
    return float(((actual-expected)**2/expected).sum())


def load_statistic():
    """Return (table, prepare, score, inputs_fn, source_label)."""
    try:
        spec = importlib.util.spec_from_file_location(
            "order_audit_072", ORDER_AUDIT_PATH
        )
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot build import spec for {ORDER_AUDIT_PATH}")
        module = importlib.util.module_from_spec(spec)
        sys.modules["order_audit_072"] = module
        spec.loader.exec_module(module)
        return (
            module.table,
            module.prepare,
            module.score,
            module.inputs,
            "imported_by_path: experiments/072-prime-bit-selector-2026-10-14/"
            "order_audit.py (table/prepare/score/inputs used verbatim)",
        )
    except Exception:
        # Fallback: verbatim copies above; inputs via the self-contained
        # stdlib-only re-expression below.
        # Coordinator edit (Batch 004 synthesis): the original fallback
        # imported experiments/070's probe.inputs, but that module imports
        # 069's offline_oracle (base58/coincurve) and order_audit.py itself
        # imports scipy — none of scipy/base58/coincurve is a CI dependency
        # (verified by D02), so that fallback would also fail in CI.
        # _inputs_fb re-expresses 070 probe.inputs() stdlib-only, exactly
        # as D02/D03 do in this batch (Bifid square/decode copied verbatim
        # from 069 bifid_audit.py; sha256 via hashlib).
        return (
            _table_fb,
            _prepare_fb,
            _score_fb,
            _inputs_fb,
            "verbatim_copies: table/prepare/score copied verbatim from "
            "experiments/072-prime-bit-selector-2026-10-14/order_audit.py "
            "(by-path import failed); inputs via self-contained stdlib "
            "re-expression of experiments/070 probe.inputs()",
        )


_BIFID_ALPHABET_FB = "ABCDEFGHIKLMNOPQRSTUVWXYZ"


def _square_fb(key: str) -> str:
    return key + "".join(c for c in _BIFID_ALPHABET_FB if c not in key)


def _decode_fb(text: str, sq: str) -> str:
    coordinates = [v for c in text for v in divmod(sq.index(c), 5)]
    n = len(text)
    return "".join(sq[5 * r + c] for r, c in zip(coordinates[:n], coordinates[n:]))


def _encode_fb(text: str, sq: str) -> str:
    rows, cols = zip(*(divmod(sq.index(c), 5) for c in text))
    coordinates = rows + cols
    return "".join(sq[5 * coordinates[i] + coordinates[i + 1]]
                   for i in range(0, len(coordinates), 2))


def _inputs_fb() -> dict:
    """Stdlib-only re-expression of experiments/070 probe.inputs()."""
    page = (ROOT / "raw/web/live/salphaseion/response.bin").read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    sq = _square_fb(key)
    decoded = _decode_fb(tail, sq)
    assert _encode_fb(decoded, sq) == tail and decoded.startswith("BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    assert len(payload) == 256 and len(set(payload)) == 23
    assert hashlib.sha256(payload.encode()).hexdigest() == (
        "1740b55ba5d224e86f61054bacd7caf90a8cf2c4418535c67d092903c4509f35"
    )
    return dict(page=page, ta=ta, compact=compact, key=key, square=sq,
                decoded=decoded, payload=payload, selector=selector,
                keep=keep)


TABLE, PREPARE, SCORE, INPUTS, STATISTIC_SOURCE = load_statistic()

# ---------------------------------------------------------------------------
# Fast chi-square for the permutation loop. Algebraically identical to
# 072's score: sum (A-E)^2/E = N * sum_{A>0} A^2/(row_sum*col_sum) - N,
# with E = row_sum*col_sum/N. Equivalence against the exact 072 score is
# asserted in the controls on every observed full and LOO table.
# ---------------------------------------------------------------------------


def fast_score(tab: np.ndarray) -> float:
    total = float(tab.sum())
    if total == 0.0:
        return 0.0
    row_sum = tab.sum(axis=1, keepdims=True)
    col_sum = tab.sum(axis=0, keepdims=True)
    denom = row_sum * col_sum
    safe = np.where(denom > 0, denom, 1.0)
    terms = np.where(tab > 0, (tab * tab) / safe, 0.0)
    return float(total * terms.sum() - total)


def exact_score(values: np.ndarray, groups: np.ndarray, n_letters: int) -> float:
    return SCORE(values, groups, n_letters, PREPARE(values, groups, n_letters))


def fast_table(values: np.ndarray, groups: np.ndarray, n_letters: int,
               n_rows: int) -> np.ndarray:
    return np.bincount(
        groups * n_letters + values, minlength=n_rows * n_letters
    ).reshape(n_rows, n_letters).astype(float)


# ---------------------------------------------------------------------------
# One object's decomposition: observed LOO deltas (exact) + conditional
# permutation null for every unit (fast score, validated vs exact).
# ---------------------------------------------------------------------------


def localise(vals, rows, cols_idx, sels, n_letters, n_rows, permutations,
             seed, exact: bool):
    """Return dict with full statistic, per-unit observed deltas and
    permutation exceedances / null moments for columns and classes."""
    n_units = N_COLUMNS + N_CLASSES
    full_exact = exact_score(vals, rows, n_letters) if exact else None
    full_fast = fast_score(fast_table(vals, rows, n_letters, n_rows))

    obs_delta_fast = np.zeros(n_units)
    obs_delta_exact = [None] * n_units
    for c in range(N_COLUMNS):
        keep = cols_idx != c
        obs_delta_fast[c] = full_fast - fast_score(
            fast_table(vals[keep], rows[keep], n_letters, n_rows)
        )
        if exact:
            obs_delta_exact[c] = full_exact - exact_score(
                vals[keep], rows[keep], n_letters
            )
    for k in range(N_CLASSES):
        keep = sels != k
        unit = N_COLUMNS + k
        obs_delta_fast[unit] = full_fast - fast_score(
            fast_table(vals[keep], rows[keep], n_letters, n_rows)
        )
        if exact:
            obs_delta_exact[unit] = full_exact - exact_score(
                vals[keep], rows[keep], n_letters
            )

    class_positions = [np.flatnonzero(sels == k) for k in range(N_CLASSES)]
    rng = np.random.default_rng(seed)
    exceed = np.zeros(n_units, dtype=int)
    full_exceed = 0
    sums = np.zeros(n_units)
    squares = np.zeros(n_units)
    full_sum = 0.0
    full_squares = 0.0
    for _ in range(permutations):
        shuffled = vals.copy()
        for positions in class_positions:
            shuffled[positions] = rng.permutation(vals[positions])
        base = (rows * n_letters + shuffled).astype(np.int64)
        full_tab = np.bincount(
            base, minlength=n_rows * n_letters
        ).reshape(n_rows, n_letters).astype(float)
        col_tabs = np.bincount(
            base * N_COLUMNS + cols_idx, minlength=n_rows * n_letters * N_COLUMNS
        ).reshape(n_rows, n_letters, N_COLUMNS)
        class_tabs = np.bincount(
            base * N_CLASSES + sels, minlength=n_rows * n_letters * N_CLASSES
        ).reshape(n_rows, n_letters, N_CLASSES)
        s_perm = fast_score(full_tab)
        full_exceed += int(s_perm >= full_fast - 1e-10)
        full_sum += s_perm
        full_squares += s_perm * s_perm
        deltas = np.empty(n_units)
        for c in range(N_COLUMNS):
            deltas[c] = s_perm - fast_score(full_tab - col_tabs[:, :, c])
        for k in range(N_CLASSES):
            deltas[N_COLUMNS + k] = s_perm - fast_score(
                full_tab - class_tabs[:, :, k]
            )
        exceed += (deltas >= obs_delta_fast - 1e-10)
        sums += deltas
        squares += deltas * deltas

    def p_value(count: int) -> float:
        return (int(count) + 1) / (permutations + 1)

    units = []
    for u in range(n_units):
        mean = float(sums[u] / permutations)
        var = max(0.0, float(squares[u] / permutations - mean * mean))
        units.append(
            {
                "observed_delta_fast": float(obs_delta_fast[u]),
                "observed_delta_exact": obs_delta_exact[u],
                "exceedances": int(exceed[u]),
                "permutations": int(permutations),
                "p_value": p_value(int(exceed[u])),
                "p_mc_standard_error": float(
                    np.sqrt(p_value(int(exceed[u])) * (1 - p_value(int(exceed[u])))
                            / (permutations + 1))
                ),
                "null_delta_mean": mean,
                "null_delta_sd": float(np.sqrt(var)),
            }
        )
    full_mean = float(full_sum / permutations)
    full_var = max(0.0, float(full_squares / permutations - full_mean * full_mean))
    return {
        "full_statistic_exact": full_exact,
        "full_statistic_fast": full_fast,
        "full_permutation": {
            "exceedances": int(full_exceed),
            "permutations": int(permutations),
            "p_value": p_value(int(full_exceed)),
            "null_mean": full_mean,
            "null_sd": float(np.sqrt(full_var)),
        },
        "units": units,  # 0..15 columns, 16..19 selector classes B/C/D/E
    }


# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------


def run_controls(objects: dict) -> dict:
    controls: dict = {}

    # 1. 072 validate() fixture: known 2x2 statistic == 8.0, scipy agreement.
    fixture_values = np.array([0] * 12 + [1] * 4 + [0] * 4 + [1] * 12)
    fixture_groups = np.array([0] * 16 + [1] * 16)
    fixture_stat = exact_score(fixture_values, fixture_groups, 2)
    scipy_stat = None
    scipy_agree = None
    try:
        from scipy.stats import chi2_contingency

        tab = np.bincount(
            fixture_groups * 2 + fixture_values, minlength=4
        ).reshape(2, 2)
        scipy_stat = float(chi2_contingency(tab, correction=False)[0])
        scipy_agree = bool(abs(scipy_stat - fixture_stat) < 1e-12)
    except Exception as exc:  # scipy unavailable: fixture value still checked
        scipy_stat = f"unavailable: {exc!r}"
        scipy_agree = None
    controls["known_2x2_fixture"] = {
        "statistic": fixture_stat,
        "expected": 8.0,
        "scipy_statistic": scipy_stat,
        "scipy_agreement": scipy_agree,
        "pass": bool(fixture_stat == 8.0 and scipy_agree is not False),
    }

    # 2. Observed-statistic reproduction vs 072 order_report.json.
    repro = {}
    repro_pass = True
    for name, obj in objects.items():
        diff = abs(obj["full_statistic_exact"] - EXPECTED_OBSERVED[name])
        repro[name] = {
            "observed": obj["full_statistic_exact"],
            "expected_072": EXPECTED_OBSERVED[name],
            "abs_diff": diff,
        }
        repro_pass = repro_pass and diff < 1e-6
    controls["observed_reproduction_vs_072"] = {**repro, "pass": bool(repro_pass)}

    # 3. Fast-score equivalence on every observed full + LOO table.
    max_diff = 0.0
    for obj in objects.values():
        for unit in obj["localisation"]["units"]:
            if unit["observed_delta_exact"] is not None:
                max_diff = max(
                    max_diff,
                    abs(unit["observed_delta_exact"] - unit["observed_delta_fast"]),
                )
        max_diff = max(
            max_diff,
            abs(obj["full_statistic_exact"] - obj["full_statistic_fast"]),
        )
    controls["fast_score_equivalence"] = {
        "max_abs_diff_exact_vs_fast": float(max_diff),
        "tolerance": 1e-8,
        "pass": bool(max_diff < 1e-8),
    }

    # 4. Positive control: order planted in exactly columns 3 and 11.
    planted_columns = [3, 11]
    n_letters_syn = 8
    syn_vals = np.empty(256, dtype=int)
    syn_rows = np.empty(256, dtype=int)
    syn_cols = np.empty(256, dtype=int)
    syn_sels = np.empty(256, dtype=int)
    for idx in range(256):
        r, c = divmod(idx, 16)
        syn_rows[idx] = r
        syn_cols[idx] = c
        syn_sels[idx] = idx % 4  # repeating B/C/D/E pattern, as in docstring
        syn_vals[idx] = (r % n_letters_syn) if c in planted_columns else (c % n_letters_syn)
    syn = localise(
        syn_vals, syn_rows, syn_cols, syn_sels, n_letters_syn, 16,
        CONTROL_PERMUTATIONS, CONTROL_SEED, exact=False,
    )
    syn_col_units = syn["units"][:N_COLUMNS]
    top2 = sorted(
        range(N_COLUMNS),
        key=lambda c: syn_col_units[c]["observed_delta_fast"],
        reverse=True,
    )[:2]
    syn_signal = [
        c for c in range(N_COLUMNS) if syn_col_units[c]["p_value"] < COL_THRESHOLD
    ]
    controls["planted_columns_positive"] = {
        "planted_columns": planted_columns,
        "top2_columns_by_delta": top2,
        "signal_carrying_columns": syn_signal,
        "per_column": [
            {
                "column": c,
                "observed_delta": syn_col_units[c]["observed_delta_fast"],
                "p_value": syn_col_units[c]["p_value"],
            }
            for c in range(N_COLUMNS)
        ],
        "permutations": CONTROL_PERMUTATIONS,
        "seed": CONTROL_SEED,
        "pass": bool(
            sorted(top2) == planted_columns and sorted(syn_signal) == planted_columns
        ),
    }

    # 5. Negative control: fully row-homogeneous synthetic (letter = col % 8
    # everywhere) -> full statistic 0, no signal-carrying column.
    neg_vals = np.array(
        [(idx % 16) % n_letters_syn for idx in range(256)], dtype=int
    )
    neg = localise(
        neg_vals, syn_rows, syn_cols, syn_sels, n_letters_syn, 16,
        CONTROL_PERMUTATIONS, CONTROL_SEED + 1, exact=False,
    )
    neg_signal = [
        c for c in range(N_COLUMNS) if neg["units"][c]["p_value"] < COL_THRESHOLD
    ]
    controls["homogeneous_negative"] = {
        "full_statistic": neg["full_statistic_fast"],
        "signal_carrying_columns": neg_signal,
        "permutations": CONTROL_PERMUTATIONS,
        "seed": CONTROL_SEED + 1,
        "pass": bool(neg_signal == []),
    }

    controls["all_pass"] = bool(
        controls["known_2x2_fixture"]["pass"]
        and controls["observed_reproduction_vs_072"]["pass"]
        and controls["fast_score_equivalence"]["pass"]
        and controls["planted_columns_positive"]["pass"]
        and controls["homogeneous_negative"]["pass"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def build_report() -> dict:
    x = INPUTS()
    payload, selector = x["payload"], x["selector"]
    source_pairs = np.array(x["keep"])

    # Cross-check payload/selector against 072's saved report (fail loud).
    saved = json.loads(ORDER_REPORT_PATH.read_text(encoding="utf-8"))
    if saved.get("payload") != payload or saved.get("selector") != selector:
        raise ValueError("payload/selector mismatch vs 072 order_report.json")

    alphabet = "".join(sorted(set(payload)))
    n_letters = len(alphabet)
    vals_all = np.array([alphabet.index(ch) for ch in payload])
    sels_all = np.array([SELECTOR_SYMBOLS.index(ch) for ch in selector])
    original_indices = np.arange(256)
    masks = {
        "full256": np.ones(256, dtype=bool),
        "after_Z": source_pairs >= 49,
    }
    if [int(masks[name].sum()) for name in OBJECT_NAMES] != [256, 211]:
        raise ValueError("object sizes are not [256, 211]")

    objects: dict = {}
    columns_records: list = []
    class_records: list = []
    signal_columns: list = []
    signal_classes: list = []
    for object_index, name in enumerate(OBJECT_NAMES):
        mask = masks[name]
        vals = vals_all[mask]
        sels = sels_all[mask]
        rows = original_indices[mask] // 16
        cols_idx = original_indices[mask] % 16
        loc = localise(
            vals, rows, cols_idx, sels, n_letters, 16,
            PERMUTATIONS, SEED + object_index, exact=True,
        )
        objects[name] = {
            "size": int(mask.sum()),
            "full_statistic_exact": loc["full_statistic_exact"],
            "full_statistic_fast": loc["full_statistic_fast"],
            "full_conditional_permutation": loc["full_permutation"],
            "localisation": loc,
        }
        full_stat = loc["full_statistic_exact"]
        for c in range(N_COLUMNS):
            unit = loc["units"][c]
            without = full_stat - unit["observed_delta_exact"]
            record = {
                "object": name,
                "column": c,
                "positions_in_object": int((cols_idx == c).sum()),
                "observed_full_statistic": full_stat,
                "statistic_without_unit": without,
                "leave_one_out_delta": unit["observed_delta_exact"],
                "delta_fraction_of_full": (
                    unit["observed_delta_exact"] / full_stat if full_stat else 0.0
                ),
                "permutation_p": unit["p_value"],
                "permutation_exceedances": unit["exceedances"],
                "permutations": unit["permutations"],
                "p_mc_standard_error": unit["p_mc_standard_error"],
                "null_delta_mean": unit["null_delta_mean"],
                "null_delta_sd": unit["null_delta_sd"],
                "bonferroni_threshold": COL_THRESHOLD,
                "signal_carrying": bool(unit["p_value"] < COL_THRESHOLD),
            }
            columns_records.append(record)
            if record["signal_carrying"]:
                signal_columns.append(
                    {"object": name, "column": c, "p_value": unit["p_value"],
                     "leave_one_out_delta": unit["observed_delta_exact"]}
                )
        for k in range(N_CLASSES):
            unit = loc["units"][N_COLUMNS + k]
            without = full_stat - unit["observed_delta_exact"]
            record = {
                "object": name,
                "symbol_class": SELECTOR_SYMBOLS[k],
                "class_index": k,
                "positions_in_object": int((sels == k).sum()),
                "observed_full_statistic": full_stat,
                "statistic_without_unit": without,
                "leave_one_out_delta": unit["observed_delta_exact"],
                "delta_fraction_of_full": (
                    unit["observed_delta_exact"] / full_stat if full_stat else 0.0
                ),
                "permutation_p": unit["p_value"],
                "permutation_exceedances": unit["exceedances"],
                "permutations": unit["permutations"],
                "p_mc_standard_error": unit["p_mc_standard_error"],
                "null_delta_mean": unit["null_delta_mean"],
                "null_delta_sd": unit["null_delta_sd"],
                "bonferroni_threshold": CLASS_THRESHOLD,
                "signal_carrying": bool(unit["p_value"] < CLASS_THRESHOLD),
            }
            class_records.append(record)
            if record["signal_carrying"]:
                signal_classes.append(
                    {"object": name, "symbol_class": SELECTOR_SYMBOLS[k],
                     "p_value": unit["p_value"],
                     "leave_one_out_delta": unit["observed_delta_exact"]}
                )

    controls = run_controls(objects)

    # Strip the bulky per-object localisation mirror (records above carry it).
    objects_out = {
        name: {
            "size": obj["size"],
            "observed_full_statistic": obj["full_statistic_exact"],
            "full_conditional_permutation": obj["full_conditional_permutation"],
        }
        for name, obj in objects.items()
    }

    return {
        "agent": "D04",
        "experiment": "076-order-signal-2026-11-29",
        "script": "experiments/076-order-signal-2026-11-29/scripts/"
                  "d04_structure_localisation.py",
        "summary": {
            "assignment": "order-signal localisation by structure: per-column "
                          "(16) and per-symbol-class (B/C/D/E) decomposition "
                          "of 072's conditional row statistic for full256 "
                          "and after-Z (211). Localisation only; no decoder "
                          "proposed, no key material derived.",
            "statistic_source": STATISTIC_SOURCE,
            "decomposition_method": "leave-one-out deltas (NOT additive): "
                                    "the statistic is a chi-square sum over "
                                    "(row-group x letter) cells, and every "
                                    "cell aggregates all 16 layout columns "
                                    "and all 4 selector classes, so no "
                                    "per-column / per-class sum of cell "
                                    "contributions exists; delta_unit = "
                                    "S_full - S_without_unit, recomputed "
                                    "with 072 prepare/score per subset",
            "null_model": "conditional (072): shuffle letters only within "
                          "their aligned B/C/D/E selector class",
            "seed": SEED,
            "objects": objects_out,
            "bonferroni_thresholds": {
                "columns": COL_THRESHOLD,
                "symbol_classes": CLASS_THRESHOLD,
            },
            "signal_carrying_columns": signal_columns,
            "signal_carrying_classes": signal_classes,
            "units_executed": len(columns_records) + len(class_records),
        },
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": dict(DECLARED_COUNTS),
        "controls": controls,
        "hits": [],
        "columns": columns_records,
        "symbol_classes": class_records,
        "signal_carrying_columns": signal_columns,
        "signal_carrying_classes": signal_classes,
    }


def main() -> int:
    try:
        report = build_report()
        ok = bool(report["controls"]["all_pass"])
        sig_c = report["signal_carrying_columns"]
        sig_k = report["signal_carrying_classes"]
        line = (
            "D04 structure localisation: objects=2/2 columns=16 classes=4 "
            f"perms/unit={PERMUTATIONS} controls_pass={ok} "
            f"signal_columns={[(s['object'], s['column']) for s in sig_c]} "
            f"signal_classes={[(s['object'], s['symbol_class']) for s in sig_k]} "
            "hits=0 -> "
            "experiments/076-order-signal-2026-11-29/results/"
            "d04_structure_localisation_report.json"
        )
    except Exception as exc:
        report = {
            "agent": "D04",
            "experiment": "076-order-signal-2026-11-29",
            "script": "experiments/076-order-signal-2026-11-29/scripts/"
                      "d04_structure_localisation.py",
            "summary": {"error": f"{type(exc).__name__}: {exc}"},
            "declared_counts": DECLARED_COUNTS,
            "executed_counts": {
                "columns": 0, "symbol_classes": 0, "objects": 0,
                "permutations_per_unit": 0,
            },
            "controls": {"all_pass": False},
            "hits": [],
            "columns": [],
            "symbol_classes": [],
            "signal_carrying_columns": [],
            "signal_carrying_classes": [],
        }
        line = (
            "D04 structure localisation: FAILED "
            f"({type(exc).__name__}: {exc}); error recorded in report -> "
            "experiments/076-order-signal-2026-11-29/results/"
            "d04_structure_localisation_report.json"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(line, flush=True)
    return 0  # Exit 0 always, per assignment.


if __name__ == "__main__":
    raise SystemExit(main())
