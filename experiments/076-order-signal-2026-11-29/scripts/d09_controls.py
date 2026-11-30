"""D09 controls for the D03/D04/D08 method families (Batch 004 / Exp 076).

CI-only by programme rule (no local execution by design). D03/D04/D08
are written in parallel, so this harness deliberately does NOT import
or read their files. It implements reference versions of the three
method families named in PROTOCOL.md, from their PROTOCOL descriptions
only, on synthetic planted material only:

  D03 family -- order-signal localisation by source span: the 072
      conditional statistic computed per span, with a within-span
      permutation null.
  D04 family -- order-signal localisation by structure: per-column
      decomposition of the 16-column layout (per-group contributions
      to the same 072 statistic), with a bag-preserving permutation
      null.
  D08 family -- combination probes: byte-wise XOR / ADD (mod 256) /
      SUB at position 0, truncated to the shorter operand (zip
      semantics).

Controls (design + pass criteria in agents/D09.md):

  1. order_signal_localisation: a synthetic 256-letter payload (seeded
     RNG 20261129, letter bag = even256's exact letter counts) with
     order planted in exactly ONE span -- the letters at the
     source_span_334_570 analogue positions sorted ascending -- must
     localise: that span and no other is significant at the
     Bonferroni threshold 0.05/8.
  2. structure_columns: a synthetic 16-column table with order planted
     in exactly 2 known columns (3 and 11, 0-based) -- the D04-style
     per-column decomposition must rank those 2 columns as the top
     contributors AND as the two smallest p-values.
  3. combination: synthetic P (seeded) and operand Q constructed so
     P XOR Q is a known gate-passing plaintext and P ADD Q (mod 256)
     is a second known gate-passing plaintext -- the D08-style op
     definitions must recover both exactly.
  4. negative_control: the fully shuffled (unplanted) payload of
     control 1, recorded explicitly as the negative control -- the
     same localisation procedure must show NO span carrying signal
     (all p >= 0.05/8).

STATISTIC SOURCE: the statistic is 072's conditional chi-square-style
score. Its three helpers (table, prepare, score) are COPIED VERBATIM
below with attribution to
experiments/072-prime-bit-selector-2026-10-14/order_audit.py, rather
than imported: importing that module would execute its module-level
sys.path insertion, its import of experiment 070's probe (which loads
real puzzle inputs), and its scipy import -- none of which a synthetic
control may touch. The copy is guarded in-script by 072's own
validate() known answers (2x2 statistic == 8.0; planted == 32.0),
recomputed through the copied code on every run.

ALL planted material is synthetic and worthless by construction. No
real candidate material, no EC implementation, no address derivation
(oracle_verified is therefore not imported). No network.

Exit code is 1 if ANY control fails, 0 only if all pass -- the C09
discipline carried from experiment 075 (agents/C09.md).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
RESULTS_DIR = EXPERIMENT / "results"
RESULTS_PATH = RESULTS_DIR / "d09_controls_report.json"

PERMS = 10_000                 # permutations per null (declared)
BONFERRONI_P = 0.05 / 8        # per-span threshold over 8 spans

PAYLOAD_SEED = 20261129        # assigned seed for the synthetic payload
SELECTOR_SEED = 20261130       # synthetic aligned selector shuffle
STRUCTURE_SEED = 20261201      # structure-control payload shuffle
STRUCTURE_NULL_SEED = 20261202  # structure-control permutation null
COMBINATION_SEED = 20261203    # combination-control free bits

# ---------------------------------------------------------------------------
# Statistic -- copied verbatim from
# experiments/072-prime-bit-selector-2026-10-14/order_audit.py
# (functions table, prepare, score; attribution per the module docstring).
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


def statistic_self_check() -> dict:
    """072 validate() known answers, recomputed via the copied code.

    (072's validate also cross-checks scipy's chi2_contingency; that
    agreement was 072's own CI-verified control and is not repeated --
    the two known-answer statistics below pin the copied arithmetic.)
    """
    values = np.array([0]*12 + [1]*4 + [0]*4 + [1]*12)
    groups = np.array([0]*16+[1]*16)
    prep = prepare(values, groups, 2)
    known = score(values, groups, 2, prep)
    plant = np.array([0]*16+[1]*16)
    prep_p = prepare(plant, groups, 2)
    planted = score(plant, groups, 2, prep_p)
    return {
        "source": "072 order_audit.py validate() known answers",
        "known_2x2_statistic": known,
        "known_2x2_expected": 8.0,
        "planted_statistic": planted,
        "planted_expected": 32.0,
        "pass": bool(known == 8.0 and planted == 32.0),
    }


# ---------------------------------------------------------------------------
# Plaintext gate -- A04 score_output via the C09 byte wrapper, copied in
# substance from experiments/075-digitstream-blobs-2026-11-29/scripts/
# c09_blob_controls.py (itself 073 A04's pre-registered scorer):
# 30 fixed English digraphs, digraph_count >= 40 AND
# 0.35 <= vowel_ratio <= 0.50, over exactly 256 A-Z bytes.
# ---------------------------------------------------------------------------

ENGLISH_DIGRAPHS = {
    "TH", "HE", "IN", "ER", "AN", "RE", "ON", "AT", "EN", "ND",
    "TI", "ES", "OR", "TE", "OF", "ED", "IS", "IT", "AL", "AR",
    "ST", "TO", "NT", "NG", "SE", "HA", "AS", "OU", "IO", "LE",
}
VOWELS = set("AEIOU")
DIGRAPH_GATE_MIN = 40
VOWEL_RATIO_GATE_MIN = 0.35
VOWEL_RATIO_GATE_MAX = 0.50
GATE_LENGTH = 256


def score_output(output: str) -> dict:
    digraph_count = sum(
        1 for i in range(len(output) - 1)
        if output[i:i + 2] in ENGLISH_DIGRAPHS
    )
    vowel_count = sum(1 for ch in output if ch in VOWELS)
    vowel_ratio = vowel_count / len(output)
    return {
        "digraph_count": digraph_count,
        "vowel_count": vowel_count,
        "vowel_ratio": vowel_ratio,
        "passes_plaintext_score_gate": bool(
            digraph_count >= DIGRAPH_GATE_MIN
            and VOWEL_RATIO_GATE_MIN <= vowel_ratio <= VOWEL_RATIO_GATE_MAX
        ),
    }


def gate_on_bytes(data: bytes) -> dict:
    result = {
        "length": len(data),
        "non_a_z_count": sum(1 for b in data if not 65 <= b <= 90),
        "score": None,
        "passes_gate": False,
        "failure_reason": None,
    }
    if len(data) != GATE_LENGTH:
        result["failure_reason"] = "length != 256 (A04 presupposition)"
        return result
    if result["non_a_z_count"]:
        result["failure_reason"] = "bytes outside A-Z (A04 presupposition)"
        return result
    result["score"] = score_output(data.decode("ascii"))
    result["passes_gate"] = result["score"]["passes_plaintext_score_gate"]
    if not result["passes_gate"]:
        result["failure_reason"] = "digraph/vowel score below A04 gate"
    return result


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Synthetic even256-like material (controls 1 and 4).
#
# Letter bag = even256's exact letter counts, read from 072's
# order_report.json payload (23-letter alphabet, 256 letters):
#   A15 B12 C6 D15 E9 F6 G20 H6 K9 L18 M18 N26 P14 Q6 R15 S26 T7 U9
#   V4 W5 X5 Y4 Z1
# Selector bag = even256's exact selector counts (B51 C80 D64 E61),
# shuffled into a synthetic ALIGNED selector (same length, same
# marginals, synthetic assignment -- not the real selector).
# ---------------------------------------------------------------------------

EVEN256_LETTER_BAG = {
    "A": 15, "B": 12, "C": 6, "D": 15, "E": 9, "F": 6, "G": 20,
    "H": 6, "K": 9, "L": 18, "M": 18, "N": 26, "P": 14, "Q": 6,
    "R": 15, "S": 26, "T": 7, "U": 9, "V": 4, "W": 5, "X": 5,
    "Y": 4, "Z": 1,
}
SELECTOR_BAG = {"B": 51, "C": 80, "D": 64, "E": 61}
ALPHABET = "".join(sorted(EVEN256_LETTER_BAG))  # 23 letters
N_LETTERS = 256

# The 8 pre-registered span definitions (D03-style), as position sets
# over the 256 payload positions. The two source spans are ANALOGUES
# scaled to the synthetic 256 payload: two disjoint 32-position blocks
# straddling rows 1-3 and 12-14 respectively, standing in for the
# payload-coordinate images of source ranges [49:285] and [334:570].
SOURCE_SPAN_A_POSITIONS = list(range(24, 56))     # span_49_285 analogue
SOURCE_SPAN_B_POSITIONS = list(range(200, 232))   # span_334_570 analogue
PLANTED_SPAN_NAME = "source_span_334_570_analogue"


def build_selector() -> list[str]:
    bag = [c for c, n in SELECTOR_BAG.items() for _ in range(n)]
    rng = np.random.default_rng(SELECTOR_SEED)
    order = rng.permutation(len(bag))
    return [bag[i] for i in order]


def build_shuffled_payload() -> list[str]:
    bag = [c for c, n in EVEN256_LETTER_BAG.items() for _ in range(n)]
    assert len(bag) == N_LETTERS
    rng = np.random.default_rng(PAYLOAD_SEED)
    order = rng.permutation(len(bag))
    return [bag[i] for i in order]


def span_definitions(selector: list[str]) -> dict[str, list[int]]:
    return {
        "selB": [i for i, s in enumerate(selector) if s == "B"],
        "selC": [i for i, s in enumerate(selector) if s == "C"],
        "selD": [i for i, s in enumerate(selector) if s == "D"],
        "selE": [i for i, s in enumerate(selector) if s == "E"],
        "first_half": list(range(0, 128)),
        "second_half": list(range(128, 256)),
        "source_span_49_285_analogue": list(SOURCE_SPAN_A_POSITIONS),
        PLANTED_SPAN_NAME: list(SOURCE_SPAN_B_POSITIONS),
    }


def span_statistic(values: np.ndarray, groups: np.ndarray,
                   positions: list[int], rng: np.random.Generator) -> dict:
    """D03-style per-span conditional statistic + within-span null.

    Statistic: 072's score() of the span's letter values against the
    original row index (position // 16), expected counts prepared
    from the span's own marginals (the conditional form). Null:
    PERMS permutations of the values WITHIN the span only (positions
    and groups fixed), p = (exceedances + 1) / (PERMS + 1), as in 072.
    """
    pos = np.array(positions)
    v = values[pos]
    g = groups[pos]
    classes = len(ALPHABET)
    prepared = prepare(v, g, classes)
    observed = score(v, g, classes, prepared)
    exceed = 0
    for _ in range(PERMS):
        if score(rng.permutation(v), g, classes, prepared) >= observed - 1e-10:
            exceed += 1
    return {
        "size": int(len(pos)),
        "observed_statistic": observed,
        "exceedances": int(exceed),
        "permutations": PERMS,
        "p_mc": (exceed + 1) / (PERMS + 1),
        "significant_at_bonferroni": bool((exceed + 1) / (PERMS + 1) < BONFERRONI_P),
    }


def localisation_run(payload_letters: list[str], selector: list[str],
                     variant_index: int) -> dict:
    values = np.array([ALPHABET.index(c) for c in payload_letters])
    groups = np.arange(N_LETTERS) // 16  # original rows, as in 072
    spans = span_definitions(selector)
    records = {}
    for span_index, (name, positions) in enumerate(spans.items()):
        rng = np.random.default_rng(
            PAYLOAD_SEED + 10_000 * variant_index + span_index)
        records[name] = span_statistic(values, groups, positions, rng)
    return records


def control_localisation_and_negative() -> tuple[dict, dict]:
    selector = build_selector()
    shuffled = build_shuffled_payload()

    # Planted payload: identical bag, identical letters outside the
    # planted span; the letters AT the planted span's positions are
    # sorted ascending (alphabet order) in position order.
    planted = list(shuffled)
    span_pos = SOURCE_SPAN_B_POSITIONS
    planted[span_pos[0]:span_pos[-1] + 1] = sorted(
        shuffled[i] for i in span_pos)

    shuffled_spans = localisation_run(shuffled, selector, variant_index=0)
    planted_spans = localisation_run(planted, selector, variant_index=1)

    shuffled_significant = [n for n, r in shuffled_spans.items()
                            if r["significant_at_bonferroni"]]
    planted_significant = [n for n, r in planted_spans.items()
                           if r["significant_at_bonferroni"]]

    negative = {
        "pass": bool(not shuffled_significant),
        "role": "negative control for the localisation procedure "
                "(control 1's unplanted payload, recorded explicitly "
                "as the negative control per the D09 assignment)",
        "payload": "fully shuffled synthetic payload, seeded RNG "
                   f"{PAYLOAD_SEED}, even256 letter bag, no planted order",
        "threshold_p": BONFERRONI_P,
        "significant_spans": shuffled_significant,
        "all_p_at_least_threshold": bool(not shuffled_significant),
        "spans": shuffled_spans,
        "payload_sha256": sha256_hex("".join(shuffled).encode("ascii")),
    }

    localisation = {
        "pass": bool(planted_significant == [PLANTED_SPAN_NAME]),
        "planted_span": PLANTED_SPAN_NAME,
        "planted_positions": [span_pos[0], span_pos[-1] + 1],
        "plant_form": "letters at the planted span's positions sorted "
                      "ascending (alphabet order) in position order; "
                      "all other positions byte-identical to the "
                      "shuffled payload; letter bag unchanged",
        "threshold_p": BONFERRONI_P,
        "significant_spans": planted_significant,
        "localised_to_planted_span_only": bool(
            planted_significant == [PLANTED_SPAN_NAME]),
        "spans": planted_spans,
        "payload_sha256": sha256_hex("".join(planted).encode("ascii")),
        "statistic_self_check": statistic_self_check(),
    }
    return localisation, negative


# ---------------------------------------------------------------------------
# Control 2 -- structure: D04-style per-column decomposition.
#
# Synthetic 256-letter table in the 16-column layout (position =
# row * 16 + column). Order is planted in exactly columns 3 and 11
# (0-based): column 3 receives the 16 smallest letters of the bag,
# column 11 the 16 largest, each sorted ascending down the rows; the
# remaining 224 letters are shuffled into the other 14 columns.
# Decomposition: the 072 statistic with groups = column index splits
# exactly into per-column contributions sum_a (O-E)^2/E; the null is
# PERMS bag-preserving global permutations of the 256 values.
# ---------------------------------------------------------------------------

PLANTED_COLUMNS = (3, 11)


def column_contributions(values: np.ndarray) -> np.ndarray:
    groups = np.arange(N_LETTERS) % 16
    tab = table(values, groups, len(ALPHABET)).astype(float)
    expected = tab.sum(1)[:, None] * tab.sum(0)[None, :] / tab.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(expected > 0, (tab - expected) ** 2 / expected, 0.0)
    return terms.sum(1)


def control_structure() -> dict:
    bag_sorted = sorted(
        c for c, n in EVEN256_LETTER_BAG.items() for _ in range(n))
    smallest = bag_sorted[:16]
    largest = bag_sorted[-16:]
    rest = bag_sorted[16:-16]
    rng = np.random.default_rng(STRUCTURE_SEED)
    rest_shuffled = [rest[i] for i in rng.permutation(len(rest))]

    letters = [""] * N_LETTERS
    rest_iter = iter(rest_shuffled)
    for row in range(16):
        for col in range(16):
            pos = row * 16 + col
            if col == PLANTED_COLUMNS[0]:
                letters[pos] = smallest[row]   # ascending down the rows
            elif col == PLANTED_COLUMNS[1]:
                letters[pos] = largest[row]    # ascending down the rows
            else:
                letters[pos] = next(rest_iter)
    values = np.array([ALPHABET.index(c) for c in letters])

    observed = column_contributions(values)
    exceed = np.zeros(16, dtype=int)
    rng_null = np.random.default_rng(STRUCTURE_NULL_SEED)
    for _ in range(PERMS):
        permuted = column_contributions(rng_null.permutation(values))
        exceed += permuted >= observed - 1e-10
    p_values = (exceed + 1) / (PERMS + 1)

    by_contrib = sorted(range(16), key=lambda c: -observed[c])
    by_p = sorted(range(16), key=lambda c: p_values[c])
    top2_contrib = sorted(by_contrib[:2])
    top2_p = sorted(by_p[:2])
    return {
        "pass": bool(top2_contrib == sorted(PLANTED_COLUMNS)
                     and top2_p == sorted(PLANTED_COLUMNS)),
        "planted_columns": list(PLANTED_COLUMNS),
        "plant_form": "column 3 = 16 smallest bag letters, column 11 = "
                      "16 largest, each sorted ascending down the rows; "
                      "remaining 224 letters shuffled into the other "
                      "14 columns; global letter bag unchanged",
        "decomposition": "per-column contributions sum_a (O-E)^2/E of "
                         "the 072 statistic with groups = column index "
                         "(position % 16); null = bag-preserving global "
                         "permutation, p = (exceed+1)/(PERMS+1)",
        "top2_by_contribution": top2_contrib,
        "top2_by_p_value": top2_p,
        "permutations_per_column_null": PERMS,
        "columns": {
            str(c): {
                "contribution": float(observed[c]),
                "exceedances": int(exceed[c]),
                "p_mc": float(p_values[c]),
                "contribution_rank": int(by_contrib.index(c) + 1),
                "planted": c in PLANTED_COLUMNS,
            }
            for c in range(16)
        },
        "payload_sha256": sha256_hex("".join(letters).encode("ascii")),
    }


# ---------------------------------------------------------------------------
# Control 3 -- combination: D08-style ops.
#
# Known plaintexts (both 256 chars, both pass the A04/C09 gate):
#   X (XOR target) = "ANOTHER" repeated, truncated -- C09's plaintext.
#   Y (ADD target) = "ANOTHIR" repeated, truncated. Y differs from X
#     only at the E positions, E(69) -> I(73): byte difference +4 =
#     2 * 2, and the AND-mask 2 must be disjoint from X's byte -- at
#     AND-mask bits P = Q = 1, so the XOR bit there is 0, hence the
#     mask must sit inside the byte's ZERO bits: 69 = 0b1000101 has
#     bit 1 clear, and 2 & 69 = 0. That disjointness is exactly the
#     byte-wise feasibility condition for one operand pair (P, Q) to
#     satisfy P XOR Q = X and P + Q = Y (mod 256) simultaneously:
#     per byte, P + Q = (P XOR Q) + 2 * (P AND Q), so Y - X must be
#     twice a mask disjoint from X. All other positions have Y = X
#     (difference 0, the empty mask).
#     (Fix round, run 46281879181: the original pair used H(72)->X(88),
#     mask 8, but 8 & 72 != 0 -- infeasible by construction, and the
#     feasibility check tested the inverted condition. Both fixed.)
# Construction per byte: bits where X AND Y-difference forces
# P = Q = 1 (the AND submask); bits of X outside the submask are free
# -- assigned to P or Q by the seeded RNG (these free bits are P's
# seeded randomness); bits outside X are 0 in both. Q is then the
# solved operand. (A fully uniform P admits no such Q for pre-chosen
# letter plaintexts; the free bits are the maximal seeded-random
# part, and the constraint is the task's own.)
# ---------------------------------------------------------------------------

X_PLAINTEXT = (b"ANOTHER" * 37)[:256]
Y_PLAINTEXT = (b"ANOTHIR" * 37)[:256]


def d08_combine(p: bytes, q: bytes, op: str) -> bytes:
    """D08-style op: byte-wise, position 0, truncate to min length."""
    if op == "xor":
        return bytes(a ^ b for a, b in zip(p, q))
    if op == "add":
        return bytes((a + b) % 256 for a, b in zip(p, q))
    if op == "sub":
        return bytes((a - b) % 256 for a, b in zip(p, q))
    raise ValueError(f"unknown op {op!r}")


def control_combination() -> dict:
    rng = np.random.default_rng(COMBINATION_SEED)
    p_bytes = bytearray(256)
    q_bytes = bytearray(256)
    construction_ok = True
    for i in range(256):
        x = X_PLAINTEXT[i]
        y = Y_PLAINTEXT[i]
        diff = (y - x) % 256
        if diff % 2 != 0:
            construction_ok = False
            break
        and_mask = diff // 2
        if and_mask & x:
            construction_ok = False
            break
        for bit in range(8):
            if (and_mask >> bit) & 1:
                p_bytes[i] |= 1 << bit
                q_bytes[i] |= 1 << bit
            elif (x >> bit) & 1:
                if int(rng.integers(0, 2)):
                    p_bytes[i] |= 1 << bit
                else:
                    q_bytes[i] |= 1 << bit
    p = bytes(p_bytes)
    q = bytes(q_bytes)

    xor_recovered = d08_combine(p, q, "xor")
    add_recovered = d08_combine(p, q, "add")
    xor_gate = gate_on_bytes(xor_recovered)
    add_gate = gate_on_bytes(add_recovered)
    truncated = d08_combine(p, q[:200], "xor")

    return {
        "pass": bool(construction_ok
                     and xor_recovered == X_PLAINTEXT
                     and add_recovered == Y_PLAINTEXT
                     and xor_gate["passes_gate"]
                     and add_gate["passes_gate"]),
        "construction_ok": bool(construction_ok),
        "construction": "per byte: AND-mask = (Y-X)/2 (disjoint from "
                        "X at every position by the choice of Y); forced "
                        "bits P=Q=1 on the mask, seeded-RNG free bits "
                        "of X split between P and Q, 0 elsewhere",
        "op_definitions": "byte-wise, position 0, truncate to min "
                          "length (zip semantics): xor, add mod 256",
        "p_sha256": sha256_hex(p),
        "q_sha256": sha256_hex(q),
        "xor_target_sha256": sha256_hex(X_PLAINTEXT),
        "add_target_sha256": sha256_hex(Y_PLAINTEXT),
        "xor_recovered_exactly": xor_recovered == X_PLAINTEXT,
        "add_recovered_exactly": add_recovered == Y_PLAINTEXT,
        "xor_gate": xor_gate,
        "add_gate": add_gate,
        "truncation_check": {
            "operand_truncated_to": 200,
            "result_length": len(truncated),
            "equals_xor_target_prefix": truncated == X_PLAINTEXT[:200],
        },
    }


# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------

def main() -> int:
    localisation, negative = control_localisation_and_negative()
    structure = control_structure()
    combination = control_combination()

    controls = {
        "order_signal_localisation": localisation,
        "structure_columns": structure,
        "combination": combination,
        "negative_control": negative,
    }
    all_pass = all(controls[name]["pass"] for name in (
        "order_signal_localisation", "structure_columns",
        "combination", "negative_control"))
    controls["all_pass"] = bool(all_pass)

    report = {
        "agent": "D09",
        "experiment": "076-order-signal-2026-11-29",
        "script": "experiments/076-order-signal-2026-11-29/scripts/"
                  "d09_controls.py",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "order_signal_localisation_pass":
                localisation["pass"],
            "structure_columns_pass": structure["pass"],
            "combination_pass": combination["pass"],
            "negative_control_pass": negative["pass"],
            "statistic_self_check_pass":
                localisation["statistic_self_check"]["pass"],
            "all_pass": bool(all_pass),
        },
        "declared_counts": {"controls": 4, "permutations_per_null": PERMS},
        "executed_counts": {"controls": 4, "permutations_per_null": PERMS},
        "controls": controls,
        "hits": [],
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        "D09 controls: localisation={loc} structure={st} "
        "combination={cb} negative={ng} all_pass={allp} -> {path}".format(
            loc=localisation["pass"],
            st=structure["pass"],
            cb=combination["pass"],
            ng=negative["pass"],
            allp=all_pass,
            path=RESULTS_PATH,
        )
    )
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
