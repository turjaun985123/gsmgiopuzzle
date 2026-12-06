"""J09 planted-carrier controls (Batch 009 / Experiment 081).

Synthetic payloads on the REAL full256 selector, each built to encode
the planted word W = "BTCSEED" (repeated cyclically to length 256) in
one order carrier -- (a) the rank stream, (b) the Lehmer code,
(c) the inversion vector -- plus (d) a Bifid machinery check (for
J07), (e) a permutation-application check (for J08), and (f) a
within-class shuffled negative per carrier. The exact construction
algorithms, recovery criteria, the hand-computed fixture for (e), and
a pre-registered counting argument showing the LITERAL (a)-(c) forms
are infeasible as specified (rank residue supply 6*ceil(m/23) < m for
every class; Lehmer / inversion tail digits forced to 0 against a
word with no residue-0 letter) are recorded in agents/J09.md, written
BEFORE this script. COORDINATOR AMENDMENT (pre-CI, pre-run,
2026-12-06, appended to agents/J09.md BEFORE this script was
amended): the literal forms are superseded by the amended forms
J02/J03 adopted for their own controls -- (a) rank: greedy
residue + 23*k assignment (smallest available k, payload order),
smallest-unused-rank fallback at saturated positions, exact recovery
of the assigned stream with word equality asserted at non-saturated
positions only; (b) Lehmer: digit = smallest value congruent to the
word residue (mod 23) within [0, m-1-k], infeasible positions
(residue > m-1-k) given one deterministic legal digit (0 at
k = m-1; residue mod (m-k) otherwise), exact recovery asserted on
feasible positions only; (c) inversion: J03's form -- plantable
positions (remaining count m-1-i >= 16) carry the word residue,
tail entries 0, exact recovery asserted on plantable positions
only (B 35, C 64, D 48, E 45; total 192). Checks (d) and (e) are
unchanged. Each construction is verified by exact recomputation.

Canonical definitions (agents/J09.md, binding): payload = 256 letters
(23-letter alphabet; value = index in sorted alphabet), aligned
selector B/C/D/E, from D02's construction. Per class c: within-class
letters L_1..L_m in payload order; order_c = indices sorted by
(letter value, index); Lehmer[k] = #{unused indices < order_c[k]};
rank of a position = its rank in its class's stable sorted order
(0-based); inversion inv_i = #{j>i in class: L_j < L_i}. Planted word
W = "BTCSEED" repeated cyclically to the stream length; word residue
of position t = alphabet index of W[t].

Attribution (copied, NOT imported -- no sibling probe script is
imported anywhere in this file):
  * payload/selector construction + Bifid square/decode: copied from
    experiments/076-order-signal-2026-11-29/scripts/
    d02_order_statistics.py (square/decode themselves verbatim from
    experiments/069-prime-balance-2026-10-13/bifid_audit.py via D02;
    build_inputs is D02's, with the LEAD square it already computes
    additionally returned for check (d)).
  * periodised Bifid encode/decode: copied from
    experiments/077-restricted-decoder-2026-11-30/scripts/
    e03_bifid_readings.py (itself copied from 073 a05_bifid2.py).
  * A09 structured-plaintext word scoring: copied verbatim from
    experiments/077-restricted-decoder-2026-11-30/scripts/
    e02_direct_readings.py (itself verbatim via 076 D08 / 075 C05
    from 073 a09_controls.py).
  * planted-control / within-class-shuffle discipline: patterned on
    experiments/080-controls-repair-2026-12-02/scripts/
    h02_concentrated_plant.py and h09_meta_controls.py.

Stdlib + numpy only. No scipy, no base58, no coincurve. No local EC
math; this probe derives NO addresses (hits = [] by construction).
Deterministic: seed 20261206 throughout. Run only in CI.
Output: experiments/081-order-as-carrier-2026-12-06/results/
        j09_planted_carrier_controls_report.json
Prints exactly one summary line. Exit 1 iff controls.all_pass False.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
OUT = EXP_DIR / "results" / "j09_planted_carrier_controls_report.json"

SEED = 20261206
WORD = "BTCSEED"
CLASSES = ("B", "C", "D", "E")
BIFID_PERIODS = (5, 7, 9)  # + full (= text length), per agents/J09.md (d)

DECLARED_COUNTS = dict(
    carriers=3,
    negatives=3,
    bifid_periods=4,
    bifid_checks=8,
    permutation_checks=2,
    classes=4,
    payload_length=256,
)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# (build_inputs; square/decode verbatim from 069 bifid_audit.py via D02).
# build_inputs additionally returns the LEAD square it computes, for
# check (d); the payload/selector/keep construction is D02's exactly.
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


def build_inputs() -> dict:
    page = PRIMARY_PAGE.read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    sq = square(key)
    decoded = decode(tail, sq)
    assert decoded.startswith("BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    assert len(payload) == 256 and len(set(payload)) == 23
    assert len(keep) == 256
    return dict(payload=payload, selector=selector, keep=keep, lead_square=sq)


# ---------------------------------------------------------------------------
# Periodised Bifid -- copied from
# experiments/077-restricted-decoder-2026-11-30/scripts/e03_bifid_readings.py
# (bifid_decode / bifid_encode; period-blocked, the final partial block
# is its own block).
# ---------------------------------------------------------------------------


def bifid_decode(text: str, sq: str, period: int) -> str:
    """Period-blocked decode: per block, split the coordinate vector."""
    pos = {ch: divmod(i, 5) for i, ch in enumerate(sq)}
    out: list[str] = []
    for b in range(0, len(text), period):
        blk = text[b : b + period]
        coords = [v for c in blk for v in pos[c]]
        n = len(blk)
        rows, cols = coords[:n], coords[n:]
        out.append("".join(sq[5 * r + c] for r, c in zip(rows, cols)))
    return "".join(out)


def bifid_encode(text: str, sq: str, period: int) -> str:
    """Exact inverse of bifid_decode, same blocking (069 encode())."""
    pos = {ch: divmod(i, 5) for i, ch in enumerate(sq)}
    out: list[str] = []
    for b in range(0, len(text), period):
        blk = text[b : b + period]
        rows = [pos[c][0] for c in blk]
        cols = [pos[c][1] for c in blk]
        coords = rows + cols
        out.append(
            "".join(
                sq[5 * coords[i] + coords[i + 1]]
                for i in range(0, len(coords), 2)
            )
        )
    return "".join(out)


# ---------------------------------------------------------------------------
# Structured-plaintext scorer -- copied verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/
# e02_direct_readings.py (which copied it verbatim from
# experiments/076-order-signal-2026-11-29/scripts/
# d08_cosmic_combinations.py, itself copied verbatim from
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py, itself copied verbatim from
# experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py;
# COMMON_WORDS / STRUCTURED_* / structured_score; A09.md section (d)).
# ---------------------------------------------------------------------------

COMMON_WORDS = sorted({
    "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "ANY", "CAN",
    "HAD", "HER", "WAS", "ONE", "OUR", "OUT", "HAS", "HIS", "HOW", "MAN",
    "NEW", "NOW", "OLD", "SEE", "TWO", "WAY", "WHO", "DID", "ITS", "LET",
    "PUT", "SAY", "SHE", "TOO", "USE", "THAT", "WITH", "HAVE", "THIS",
    "WILL", "YOUR", "FROM", "THEY", "KNOW", "WANT", "BEEN", "GOOD", "MUCH",
    "SOME", "TIME", "VERY", "WHEN", "COME", "HERE", "JUST", "LIKE", "LONG",
    "MAKE", "MANY", "MORE", "ONLY", "OVER", "SUCH", "TAKE", "THAN", "THEM",
    "WELL", "WERE", "WHAT", "YEAR", "WORK", "BACK", "CALL", "FIRST", "WORLD",
    "EVEN", "FIND", "GIVE", "HOUSE", "LARGE", "LEARN", "NEVER", "OTHER",
    "PLACE", "POINT", "RIGHT", "SMALL", "SOUND", "SPELL", "STILL", "STUDY",
    "THOSE", "THERE", "THESE", "THINK", "THREE", "WATER", "WHERE", "WHICH",
    "WRITE", "WOULD", "ABOUT", "AFTER", "AGAIN", "BELOW", "COULD", "EVERY",
    "FIRST", "FOUND", "GREAT", "MIGHT", "MUSIC", "NIGHT", "LIGHT", "UNDER",
    "STORY", "WHILE", "BEGIN", "EARTH", "EYES", "FATHER", "FEET", "FOOD",
    "GROUP", "HANDS", "KIND", "LETTER", "MOTHER", "ONCE", "PAPER", "RIVER",
    "SCHOOL", "SEA", "SECOND", "SENTENCE", "SOMETHING", "THOUGHT", "TOGETHER",
    "WHITE", "CHILDREN", "EXAMPLE", "IMPORTANT", "MOUNTAIN", "QUESTION",
    "ANSWER", "DIFFERENT", "FOLLOW", "PICTURE", "PRIVATE", "KEY", "SEED",
    "BITCOIN", "SECRET", "ADDRESS", "TAKE", "PLANTED", "BRAIN", "WALLET",
}, key=len, reverse=True)

STRUCTURED_COVERAGE_THRESHOLD = 0.65
STRUCTURED_MIN_LENGTH = 128


def structured_score(text: str) -> dict:
    """Greedy longest-match word coverage of the upper-cased text."""
    t = "".join(ch for ch in text.upper() if "A" <= ch <= "Z")
    covered = 0
    i = 0
    while i < len(t):
        hit = 0
        for w in COMMON_WORDS:
            if t.startswith(w, i):
                hit = len(w)
                break
        if hit:
            covered += hit
            i += hit
        else:
            i += 1
    coverage = covered / len(t) if t else 0.0
    top = Counter(t).most_common(1)[0][1] / len(t) if t else 1.0
    return {
        "scored_length": len(t),
        "covered_chars": covered,
        "coverage": coverage,
        "max_char_fraction": top,
        "threshold_coverage": STRUCTURED_COVERAGE_THRESHOLD,
        "threshold_min_length": STRUCTURED_MIN_LENGTH,
        "passes_scoring_half_only": bool(
            len(t) >= STRUCTURED_MIN_LENGTH
            and coverage >= STRUCTURED_COVERAGE_THRESHOLD
            and top <= 0.25),
        "note": ("Scoring half only. Full plaintext gate also requires the "
                 "shuffle-max condition and planted/inverse pass (A09.md d)."),
    }


# ---------------------------------------------------------------------------
# Order-carrier machinery -- J09's own copies, implemented from the
# canonical definitions in agents/J09.md. Values are letter values
# (index in the sorted 23-letter alphabet); positions are global
# payload indices; classes are the aligned selector symbols.
# ---------------------------------------------------------------------------


def class_positions(selector: str) -> dict:
    return {
        c: [i for i, s in enumerate(selector) if s == c] for c in CLASSES
    }


def sorted_order_local(values: list, positions: list) -> list:
    """order_c as class-local indices, sorted by (letter value, index)."""
    return sorted(
        range(len(positions)),
        key=lambda j: (values[positions[j]], positions[j]),
    )


def rank_stream(values: list, selector: str) -> list:
    """Rank of each position in its class's stable sorted order,
    read in payload order (J02's stream)."""
    ranks = [0] * len(values)
    for positions in class_positions(selector).values():
        for r, j in enumerate(sorted_order_local(values, positions)):
            ranks[positions[j]] = r
    return ranks


def lehmer_stream(values: list, selector: str) -> list:
    """Lehmer digits per class, concatenated in class order B,C,D,E
    (J01's stream). Lehmer[k] = #{unused indices < order_c[k]}."""
    digits: list[int] = []
    positions_by_class = class_positions(selector)
    for c in CLASSES:
        positions = positions_by_class[c]
        unused = list(range(len(positions)))
        for j in sorted_order_local(values, positions):
            digits.append(unused.index(j))
            unused.remove(j)
    return digits


def inversion_stream(values: list, selector: str) -> list:
    """inv_i = #{j>i in class: L_j < L_i}, read in payload order
    (J03's stream)."""
    inv = [0] * len(values)
    for positions in class_positions(selector).values():
        letters = [values[p] for p in positions]
        for a in range(len(positions)):
            inv[positions[a]] = sum(
                1 for b in range(a + 1, len(positions))
                if letters[b] < letters[a]
            )
    return inv


def stream_text(stream: list, alphabet: str) -> str:
    return "".join(alphabet[d % 23] for d in stream)


def int_stream_sha256(values: list) -> str:
    """Hash of an integer stream (synthetic values may exceed the
    23-letter alphabet range, so they are hashed as bytes v % 256,
    never mapped through the alphabet)."""
    return sha256_hex(bytes(v % 256 for v in values))


# ---------------------------------------------------------------------------
# Carrier constructions (agents/J09.md (a)-(c) AS AMENDED by the
# Coordinator amendment of 2026-12-06 appended to agents/J09.md,
# binding). Synthetic letter values are DISTINCT per class (the
# assigned rank / rank index / permutation value itself, as in
# J02's and J03's amended controls), not realised through the real
# payload's letter multiset. Realisation is verified by exact
# recomputation of the carrier stream from the synthetic payload.
# ---------------------------------------------------------------------------


def build_rank_carrier(real_values, selector, alphabet, w256, residues):
    """(a) RANK, J02's amended form: greedy residue + 23*k assignment
    (smallest available k, payload order); at saturated positions
    (no unused rank with the demanded residue) the smallest unused
    rank is assigned as the recorded fallback. Synthetic value :=
    assigned rank. Recovery: assigned stream recovered EXACTLY and
    mod-23 text == W at every non-saturated position."""
    positions_by_class = class_positions(selector)
    assigned_rank: dict[int, int] = {}
    saturated_by_class: dict[str, dict] = {}
    saturated_positions: list[int] = []
    for c in CLASSES:
        positions = positions_by_class[c]
        m = len(positions)
        unused = set(range(m))
        class_saturated = []
        for local_i, p in enumerate(positions):
            res = residues[p]  # demand: word residue of global index t=p
            chosen = None
            k = 0
            while res + 23 * k < m:
                candidate = res + 23 * k
                if candidate in unused:
                    chosen = candidate
                    break
                k += 1
            if chosen is None:
                class_saturated.append(dict(
                    selector_class=c, class_local_index=local_i,
                    global_index=p, demanded_residue=res,
                ))
                saturated_positions.append(p)
                chosen = min(unused)  # smallest-unused-rank fallback
            unused.remove(chosen)
            assigned_rank[p] = chosen
        saturated_by_class[c] = dict(
            count=len(class_saturated), positions=class_saturated,
        )
    synthetic = [assigned_rank[p] for p in range(len(real_values))]
    assigned_stream = list(synthetic)
    recomputed = rank_stream(synthetic, selector)
    realisation_verified = bool(recomputed == assigned_stream)
    recovered = stream_text(recomputed, alphabet)
    saturated_set = set(saturated_positions)
    word_match_nonsaturated = bool(all(
        recovered[p] == w256[p]
        for p in range(len(real_values)) if p not in saturated_set
    ))
    return dict(
        carrier="rank", feasible=True, failures=[],
        synthetic_values=synthetic,
        reference_stream=assigned_stream,
        negative_subset=[p for p in range(len(real_values))
                         if p not in saturated_set],
        saturated_positions=saturated_positions,
        saturated_count=len(saturated_positions),
        saturated_by_class=saturated_by_class,
        realisation_verified=realisation_verified,
        word_match_nonsaturated=word_match_nonsaturated,
        recovered_text_sha256=sha256_hex(recovered.encode("ascii")),
        recovered_exact=bool(
            realisation_verified and word_match_nonsaturated
        ),
    )


def build_lehmer_carrier(real_values, selector, alphabet, w256, residues):
    """(b) LEHMER, amended bounded-digit form: digit = smallest value
    congruent to the word residue (mod 23) within [0, m-1-k] (digit =
    residue when residue <= m-1-k). Positions where the residue
    exceeds m-1-k are INFEASIBLE and receive one deterministic legal
    digit: 0 at k = m-1; residue mod (m-k) for other infeasible k.
    order_c[k] = digit-th smallest unused class-local index; the
    class-local position order_c[k] receives synthetic value k.
    Recovery: intended stream recovered EXACTLY, word equality
    asserted on FEASIBLE positions only."""
    positions_by_class = class_positions(selector)
    digits_by_class: dict[str, list] = {}
    infeasible_by_class: dict[str, dict] = {}
    infeasible_positions: list[int] = []
    feasible_positions: list[int] = []
    offset = 0
    for c in CLASSES:
        positions = positions_by_class[c]
        m = len(positions)
        digits = []
        class_infeasible = []
        for k in range(m):
            t = offset + k  # concatenated stream position
            res = residues[t]
            bound = m - 1 - k
            if res > bound:
                # Single deterministic rule for infeasible positions.
                digit = 0 if k == m - 1 else res % (m - k)
                class_infeasible.append(dict(
                    selector_class=c, k=k, stream_position=t,
                    demanded_residue=res, bound=bound,
                    digit_assigned=digit,
                ))
                infeasible_positions.append(t)
            else:
                digit = res  # smallest value == res (mod 23) in bound
                feasible_positions.append(t)
            digits.append(digit)
        digits_by_class[c] = digits
        infeasible_by_class[c] = dict(
            count=len(class_infeasible), positions=class_infeasible,
        )
        offset += m
    synthetic = [0] * len(real_values)
    intended_digits: list[int] = []
    for c in CLASSES:
        positions = positions_by_class[c]
        unused = list(range(len(positions)))
        order_local = []
        for digit in digits_by_class[c]:
            order_local.append(unused.pop(digit))
        intended_digits.extend(digits_by_class[c])
        for k, local_j in enumerate(order_local):
            synthetic[positions[local_j]] = k
    recomputed = lehmer_stream(synthetic, selector)
    realisation_verified = bool(recomputed == intended_digits)
    recovered = stream_text(recomputed, alphabet)
    word_match_feasible = bool(all(
        recovered[t] == w256[t] for t in feasible_positions
    ))
    return dict(
        carrier="lehmer", feasible=True, failures=[],
        synthetic_values=synthetic,
        reference_stream=intended_digits,
        negative_subset=feasible_positions,
        infeasible_positions=infeasible_positions,
        infeasible_count=len(infeasible_positions),
        infeasible_by_class=infeasible_by_class,
        feasible_count=len(feasible_positions),
        realisation_verified=realisation_verified,
        word_match_feasible=word_match_feasible,
        recovered_text_sha256=sha256_hex(recovered.encode("ascii")),
        recovered_exact=bool(
            realisation_verified and word_match_feasible
        ),
    )


def build_inversion_carrier(real_values, selector, alphabet, w256, residues):
    """(c) INVERSION, J03's amended form: plantable positions are
    those with remaining count (m-1-i) >= 16 (the maximum W residue);
    plantable positions carry the demanded word residue, tail
    entries carry 0. Per-class plantable counts from the real class
    sizes: B 35, C 64, D 48, E 45 (total 192). The target vector
    determines the payload by the Lehmer construction: v_i = the
    inv_i-th smallest unused rank; synthetic value at class-local
    position i is v_i. Recovery: intended stream recovered EXACTLY,
    word equality asserted on PLANTABLE positions only."""
    positions_by_class = class_positions(selector)
    inv_by_class: dict[str, list] = {}
    plantable_by_class: dict[str, dict] = {}
    plantable_positions: list[int] = []
    for c in CLASSES:
        positions = positions_by_class[c]
        m = len(positions)
        inv = []
        class_plantable = []
        for local_i, p in enumerate(positions):
            if m - 1 - local_i >= 16:
                inv.append(residues[p])  # word residue of global index
                class_plantable.append(p)
                plantable_positions.append(p)
            else:
                inv.append(0)  # tail entry
        inv_by_class[c] = inv
        plantable_by_class[c] = dict(
            count=len(class_plantable), positions=class_plantable,
        )
    synthetic = [0] * len(real_values)
    intended_stream = [0] * len(real_values)
    for c in CLASSES:
        positions = positions_by_class[c]
        unused = list(range(len(positions)))
        for local_i, p in enumerate(positions):
            v_i = unused.pop(inv_by_class[c][local_i])
            synthetic[p] = v_i
            intended_stream[p] = inv_by_class[c][local_i]
    recomputed = inversion_stream(synthetic, selector)
    realisation_verified = bool(recomputed == intended_stream)
    recovered = stream_text(recomputed, alphabet)
    word_match_plantable = bool(all(
        recovered[p] == w256[p] for p in plantable_positions
    ))
    return dict(
        carrier="inversion", feasible=True, failures=[],
        synthetic_values=synthetic,
        reference_stream=intended_stream,
        negative_subset=plantable_positions,
        plantable_positions=plantable_positions,
        plantable_count=len(plantable_positions),
        plantable_by_class=plantable_by_class,
        realisation_verified=realisation_verified,
        word_match_plantable=word_match_plantable,
        recovered_text_sha256=sha256_hex(recovered.encode("ascii")),
        recovered_exact=bool(
            realisation_verified and word_match_plantable
        ),
    )


# ---------------------------------------------------------------------------
# (e) Permutation application (J08 pattern): gather = apply the
# within-class sorting permutation to the letters themselves (classes
# in order, concatenated); scatter = its exact inverse.
# ---------------------------------------------------------------------------


def gather(text: str, selector: str, classes) -> str:
    out: list[str] = []
    for c in classes:
        positions = [i for i, s in enumerate(selector) if s == c]
        order = sorted(positions, key=lambda p: (text[p], p))
        out.extend(text[p] for p in order)
    return "".join(out)


def scatter(gathered: str, selector: str, classes, template: str) -> str:
    result = list(template)
    offset = 0
    for c in classes:
        positions = [i for i, s in enumerate(selector) if s == c]
        order = sorted(positions, key=lambda p: (template[p], p))
        segment = gathered[offset:offset + len(positions)]
        offset += len(positions)
        for j, p in enumerate(order):
            result[p] = segment[j]
    return "".join(result)


# ---------------------------------------------------------------------------
# Main control run.
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text())
    payload = report_doc["payload"]
    selector = report_doc["selector"]

    built = build_inputs()
    base_ok = bool(
        built["payload"] == payload and built["selector"] == selector
    )
    lead_square = built["lead_square"]

    alphabet = "".join(sorted(set(payload)))
    real_values = [alphabet.index(c) for c in payload]
    w256 = (WORD * 37)[:256]
    residues = [alphabet.index(c) for c in w256]
    positions_by_class = class_positions(selector)
    class_sizes = {c: len(positions_by_class[c]) for c in CLASSES}

    # ---- (a)-(c): carrier constructions ------------------------------
    builders = dict(
        rank=build_rank_carrier,
        lehmer=build_lehmer_carrier,
        inversion=build_inversion_carrier,
    )
    stream_fns = dict(
        rank=rank_stream, lehmer=lehmer_stream, inversion=inversion_stream,
    )
    carriers = {}
    for name in ("rank", "lehmer", "inversion"):
        carriers[name] = builders[name](
            real_values, selector, alphabet, w256, residues
        )

    # ---- (d): Bifid machinery check ----------------------------------
    bifid_text = payload[:100]
    bifid_period_list = list(BIFID_PERIODS) + [len(bifid_text)]
    bifid_records = []
    bifid_checks_run = 0
    for period in bifid_period_list:
        enc_then_dec = bifid_decode(
            bifid_encode(bifid_text, lead_square, period),
            lead_square, period,
        )
        dec_then_enc = bifid_encode(
            bifid_decode(bifid_text, lead_square, period),
            lead_square, period,
        )
        bifid_checks_run += 2
        bifid_records.append(dict(
            period=period,
            period_label="full" if period == len(bifid_text) else period,
            encode_then_decode_exact=bool(enc_then_dec == bifid_text),
            decode_then_encode_exact=bool(dec_then_enc == bifid_text),
            passed=bool(
                enc_then_dec == bifid_text and dec_then_enc == bifid_text
            ),
        ))
    bifid_passed = bool(all(r["passed"] for r in bifid_records))

    # ---- (e): permutation-application check ---------------------------
    fixture_text = "DBACBADC"
    fixture_selector = "BCBCBCBC"
    fixture_gathered = gather(fixture_text, fixture_selector, ("B", "C"))
    fixture_roundtrip = scatter(
        fixture_gathered, fixture_selector, ("B", "C"), fixture_text
    )
    fixture_passed = bool(
        fixture_gathered == "ABDDABCC"
        and fixture_roundtrip == fixture_text
    )
    real_gathered = gather(payload, selector, CLASSES)
    real_roundtrip = scatter(real_gathered, selector, CLASSES, payload)
    real_perm_passed = bool(real_roundtrip == payload)
    permutation_passed = bool(fixture_passed and real_perm_passed)

    # ---- (f): negatives (amended criteria, agents/J09.md amendment) --
    # Within-class shuffle, seed 20261206, fresh RNG stream per carrier.
    # rank: shuffled stream must NOT recover the assigned stream (full
    # stream) and must NOT match W on the non-saturated set. lehmer:
    # asserted on the feasible set. inversion: asserted on the
    # plantable set.
    negatives = {}
    for name in ("rank", "lehmer", "inversion"):
        record = carriers[name]
        synthetic = list(record["synthetic_values"])
        reference = record["reference_stream"]
        subset = record["negative_subset"]
        shuffled = list(synthetic)
        rng = np.random.default_rng(SEED)  # fresh stream per carrier
        for c in CLASSES:
            positions = positions_by_class[c]
            permuted = rng.permutation(
                np.array([synthetic[p] for p in positions])
            )
            for j, p in enumerate(positions):
                shuffled[p] = int(permuted[j])
        recomputed = stream_fns[name](shuffled, selector)
        recovered = stream_text(recomputed, alphabet)
        gate = structured_score(recovered)
        gate_pass = bool(gate["passes_scoring_half_only"])
        subset_stream_differs = bool(any(
            recomputed[i] != reference[i] for i in subset
        ))
        subset_text_differs = bool(any(
            recovered[i] != w256[i] for i in subset
        ))
        if name == "rank":
            clean = bool(
                recomputed != reference and subset_text_differs
            )
        else:
            clean = bool(subset_stream_differs and subset_text_differs)
        negatives[name] = dict(
            carrier=name, outcome="run",
            subset_kind=dict(
                rank="non_saturated_positions",
                lehmer="feasible_positions",
                inversion="plantable_positions",
            )[name],
            subset_size=len(subset),
            shuffled_values_sha256=int_stream_sha256(shuffled),
            recovered_text_sha256=sha256_hex(recovered.encode("ascii")),
            recovered_equals_word=bool(recovered == w256),
            stream_recovers_reference=bool(recomputed == reference),
            subset_stream_differs=subset_stream_differs,
            subset_text_differs=subset_text_differs,
            gate_pass=gate_pass,
            gate_score=gate,
            clean=clean,
        )
    negatives_clean = bool(all(n["clean"] for n in negatives.values()))

    # ---- Controls -------------------------------------------------------
    carrier_records = {}
    for name in ("rank", "lehmer", "inversion"):
        record = carriers[name]
        carrier_records[name] = dict(
            feasible=bool(record["feasible"]),
            failures=record["failures"],
            realisation_verified=bool(record["realisation_verified"]),
            recovered_exact=bool(record["recovered_exact"]),
            synthetic_values_sha256=int_stream_sha256(
                record["synthetic_values"]
            ),
            passed=bool(record["recovered_exact"]),
        )
    # Descriptive amended-form records (not shared declared keys).
    carrier_records["rank"].update(dict(
        saturated_count=carriers["rank"]["saturated_count"],
        saturated_by_class=carriers["rank"]["saturated_by_class"],
        word_match_nonsaturated=bool(
            carriers["rank"]["word_match_nonsaturated"]
        ),
    ))
    carrier_records["lehmer"].update(dict(
        infeasible_count=carriers["lehmer"]["infeasible_count"],
        infeasible_by_class=carriers["lehmer"]["infeasible_by_class"],
        feasible_count=carriers["lehmer"]["feasible_count"],
        word_match_feasible=bool(
            carriers["lehmer"]["word_match_feasible"]
        ),
    ))
    carrier_records["inversion"].update(dict(
        plantable_count=carriers["inversion"]["plantable_count"],
        plantable_by_class=carriers["inversion"]["plantable_by_class"],
        word_match_plantable=bool(
            carriers["inversion"]["word_match_plantable"]
        ),
    ))

    controls = dict(
        base_construction_verification=dict(
            passed=base_ok,
            payload_matches_order_report=bool(built["payload"] == payload),
            selector_matches_order_report=bool(
                built["selector"] == selector
            ),
            class_sizes=class_sizes,
        ),
        carriers=carrier_records,
        bifid=dict(
            passed=bifid_passed,
            square="LEAD (D02 square() over the LEAD91 first-occurrence key)",
            text="first 100 characters of the real payload",
            periods=bifid_records,
        ),
        permutation_application=dict(
            passed=permutation_passed,
            fixture=dict(
                text=fixture_text, selector=fixture_selector,
                expected_gather="ABDDABCC",
                observed_gather=fixture_gathered,
                gather_exact=bool(fixture_gathered == "ABDDABCC"),
                scatter_roundtrip_exact=bool(
                    fixture_roundtrip == fixture_text
                ),
                passed=fixture_passed,
            ),
            real_payload=dict(
                gather_sha256=sha256_hex(real_gathered.encode("ascii")),
                scatter_roundtrip_exact=real_perm_passed,
                passed=real_perm_passed,
            ),
        ),
        negatives=negatives,
        negatives_clean=negatives_clean,
    )
    all_pass = bool(
        base_ok
        and all(r["passed"] for r in carrier_records.values())
        and bifid_passed
        and permutation_passed
        and negatives_clean
    )
    controls["all_pass"] = all_pass

    executed_counts = dict(
        carriers=3,
        negatives=3,
        bifid_periods=len(bifid_period_list),
        bifid_checks=bifid_checks_run,
        permutation_checks=2,
        classes=len(CLASSES),
        payload_length=len(payload),
        # Executed-only descriptive keys (not in declared_counts).
        rank_saturated_positions=carriers["rank"]["saturated_count"],
        lehmer_infeasible_positions=carriers["lehmer"][
            "infeasible_count"
        ],
        lehmer_feasible_positions=carriers["lehmer"]["feasible_count"],
        inversion_plantable_positions=carriers["inversion"][
            "plantable_count"
        ],
    )

    summary = (
        f"J09 planted-carrier controls: base_ok={base_ok} "
        f"rank_feasible={carrier_records['rank']['feasible']} "
        f"lehmer_feasible={carrier_records['lehmer']['feasible']} "
        f"inversion_feasible={carrier_records['inversion']['feasible']} "
        f"bifid={bifid_passed} permutation={permutation_passed} "
        f"negatives_clean={negatives_clean} all_pass={all_pass} hits=0"
    )

    report = dict(
        agent="J09",
        experiment="081-order-as-carrier-2026-12-06",
        script=(
            "experiments/081-order-as-carrier-2026-12-06/scripts/"
            "j09_planted_carrier_controls.py"
        ),
        summary=summary,
        seed=SEED,
        declared_counts=DECLARED_COUNTS,
        executed_counts=executed_counts,
        controls=controls,
        hits=[],
        construction=dict(
            source=(
                "experiments/072-prime-bit-selector-2026-10-14/"
                "order_report.json (payload + aligned selector); "
                "payload/selector rebuilt by D02's build_inputs "
                "(copied, not imported) and checked for exact string "
                "equality"
            ),
            payload_sha256=sha256_hex(payload.encode("ascii")),
            selector_sha256=sha256_hex(selector.encode("ascii")),
            alphabet=alphabet,
            alphabet_size=len(alphabet),
            word=WORD,
            word_residues={c: alphabet.index(c) for c in sorted(set(WORD))},
            class_sizes=class_sizes,
            realisation=(
                "AMENDED (Coordinator amendment, 2026-12-06): synthetic "
                "letter values are distinct per class -- rank: the "
                "assigned rank itself (greedy residue + 23*k, smallest "
                "unused rank fallback at saturated positions); "
                "lehmer: the rank index k at position order_c[k] "
                "(digits: residue within bound, else 0 at k = m-1 or "
                "residue mod (m-k)); inversion: the Lehmer-construction "
                "value v_i (plantable positions carry the word residue, "
                "tail entries 0). Realisation verified by exact "
                "recomputation of each carrier stream."
            ),
        ),
        pre_registered_expectation=(
            "agents/J09.md counting argument: the LITERAL forms are "
            "infeasible for every class ((a) rank usable-rank supply "
            "6*ceil(m/23) = 18/24/18/18 < class sizes 51/80/64/61; "
            "(b) Lehmer and (c) inversion last digit / last entry "
            "forced to 0, demanded W residues are {1,2,3,4,15,16}, "
            "never 0). Coordinator amendment (2026-12-06, pre-CI, "
            "pre-run, appended to agents/J09.md): the amended "
            "J02/J03 forms recorded there are binding -- rank exact "
            "on non-saturated positions, Lehmer exact on feasible "
            "positions, inversion exact on the 192 plantable "
            "positions (B 35, C 64, D 48, E 45). Under the amended "
            "forms all_pass is attainable; (d), (e) and the base "
            "construction verification are unchanged."
        ),
        limitations=(
            "Control only. Word equality is asserted exactly where "
            "the amended constructions can carry it (rank: "
            "non-saturated positions; Lehmer: feasible positions; "
            "inversion: plantable positions); saturated / infeasible "
            "/ tail positions carry recorded fallback or tail digits "
            "and are excluded from the word assertions by design. "
            "This probe says nothing about the real payload's own "
            "rank / Lehmer / inversion streams; those readings belong "
            "to J01/J02/J03, gated by this control's verdict."
        ),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(summary)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
