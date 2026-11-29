"""A09 controls for Batch 001 / Experiment 073 (GSMG 5 BTC puzzle).

Generic controls for any positional candidate rule from A02-A08:

  (a) planted example: a KNOWN columnar transposition (width 16, key from
      BTCSEED) applied to a KNOWN plaintext must be recovered exactly by the
      decoder implemented here (self-test of the decoder machinery only --
      the columnar rule is a control vehicle, not a hypothesis);
  (b) inverse verification: for this bijective exemplar, permutation is a
      bijection and decode(encode(x)) == x / encode(decode(y)) == y on
      fixed vectors including ragged lengths;
  (c) selector-preserving shuffle null for the 16-column row statistic of
      072 (letters shuffled only within their aligned B/C/D/E class);
  (d) the pre-registered structured-plaintext scorer (see agents/A09.md).

Plus oracle controls: positive control key=1, negative control
sha256(payload) as a dummy candidate, and payload/selector integrity.

Design checks are RECORDED in the JSON report, never asserted: this script
must not crash CI on a failed design check. It writes
results/a09_controls_report.json next to this experiment and prints a
one-line summary.

Trial counts: A09.md declares N=10000 for judging claims; 072's standard is
100000 trials. This CI script runs a screening null of 2000 trials only
(runtime-modest); its p-value resolution is ~5e-4 and it must not be
reported as a 10000- or 100000-trial result.

Stdlib only. No network. No local test semantics: run only in CI.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
ROOT = EXPERIMENT.parents[1]
ORDER_REPORT = (
    ROOT / "experiments" / "072-prime-bit-selector-2026-10-14" / "order_report.json"
)
RESULTS_PATH = EXPERIMENT / "results" / "a09_controls_report.json"

SEED = 20261129
DESIGN_TRIALS = 10000          # declared in A09.md for judging claims
STANDARD_072_TRIALS = 100000   # 072 order_audit.py standard
SCREENING_TRIALS = 2000        # what this CI script actually runs
REFERENCE_FULL256_ROW_STATISTIC = 414.9997557997558  # from 072 order_report.json

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]
KEY1_HEX = "00" * 31 + "01"
KEY1_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}

# ---------------------------------------------------------------------------
# Pure-python secp256k1 -> P2PKH derivation, copied from
# scripts/derive_address.py (stdlib only).
# ---------------------------------------------------------------------------

P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
ALPHABET_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _inv(a: int, m: int) -> int:
    return pow(a, m - 2, m)


def _pt_add(ax, ay, bx, by):
    if ax is None:
        return bx, by
    if bx is None:
        return ax, ay
    if ax == bx and ay == by:
        lam = (3 * ax * ax) * _inv(2 * ay, P) % P
    else:
        lam = (by - ay) * _inv(bx - ax, P) % P
    rx = (lam * lam - ax - bx) % P
    ry = (lam * (ax - rx) - ay) % P
    return rx, ry


def _scalar_mult(k: int):
    rx, ry = None, None
    qx, qy = GX, GY
    while k:
        if k & 1:
            rx, ry = _pt_add(rx, ry, qx, qy)
        qx, qy = _pt_add(qx, qy, qx, qy)
        k >>= 1
    return rx, ry


def _hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


def _b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = ALPHABET_B58[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


def privkey_to_address(hexkey: str, compressed: bool = True) -> str:
    k = int.from_bytes(bytes.fromhex(hexkey), "big")
    x, y = _scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return _b58check(b"\x00" + _hash160(pubkey))


# ---------------------------------------------------------------------------
# (a)+(b) Planted columnar transposition exemplar.
# Width 16; column c gets key letter BTCSEED[c mod 7]; columns are read in
# ascending (key letter, column index) order. Write row-wise, read columns.
# ---------------------------------------------------------------------------

COLUMNAR_WIDTH = 16
COLUMNAR_KEY_PHRASE = "BTCSEED"
PLANTED_PLAINTEXT = "PACKMYBOXWITHFIVEDOZENLIQUORJUGS" * 8  # 32 * 8 = 256


def column_order(width: int = COLUMNAR_WIDTH, key: str = COLUMNAR_KEY_PHRASE):
    """Column read order: sort by (key letter for that column, column index)."""
    return sorted(range(width), key=lambda c: (key[c % len(key)], c))


def _column_lengths(length: int, width: int):
    """Length of each column when `length` chars are written row-wise."""
    full_rows, rem = divmod(length, width)
    return [full_rows + (1 if (rem and c < rem) else 0) for c in range(width)]


def columnar_encode(text: str, width: int = COLUMNAR_WIDTH,
                    key: str = COLUMNAR_KEY_PHRASE) -> str:
    order = column_order(width, key)
    columns = [""] * width
    for i, ch in enumerate(text):
        columns[i % width] += ch
    return "".join(columns[c] for c in order)


def columnar_decode(text: str, width: int = COLUMNAR_WIDTH,
                    key: str = COLUMNAR_KEY_PHRASE) -> str:
    order = column_order(width, key)
    lengths = _column_lengths(len(text), width)
    columns = [""] * width
    pos = 0
    for c in order:
        columns[c] = text[pos:pos + lengths[c]]
        pos += lengths[c]
    out = []
    for i in range(len(text)):
        out.append(columns[i % width][i // width])
    return "".join(out)


def columnar_permutation(length: int, width: int = COLUMNAR_WIDTH,
                         key: str = COLUMNAR_KEY_PHRASE):
    """perm[i] = output position of input char i, for the encode above."""
    order = column_order(width, key)
    lengths = _column_lengths(length, width)
    offsets = {}
    pos = 0
    for c in order:
        offsets[c] = pos
        pos += lengths[c]
    perm = [0] * length
    for i in range(length):
        c, r = i % width, i // width
        perm[i] = offsets[c] + r
    return perm


def planted_and_inverse_checks(payload: str, selector: str) -> dict:
    out: dict = {"width": COLUMNAR_WIDTH, "key_phrase": COLUMNAR_KEY_PHRASE,
                 "column_order": column_order()}
    # (a) planted example.
    cipher = columnar_encode(PLANTED_PLAINTEXT)
    recovered = columnar_decode(cipher)
    out["planted"] = {
        "plaintext_length": len(PLANTED_PLAINTEXT),
        "ciphertext_differs_from_plaintext": cipher != PLANTED_PLAINTEXT,
        "letter_bag_preserved": Counter(cipher) == Counter(PLANTED_PLAINTEXT),
        "recovered_equals_plaintext": recovered == PLANTED_PLAINTEXT,
    }
    out["planted"]["pass"] = all(out["planted"][k] for k in (
        "ciphertext_differs_from_plaintext", "letter_bag_preserved",
        "recovered_equals_plaintext"))
    # (b) inverse verification on fixed vectors, incl. ragged lengths.
    rng = random.Random(SEED)
    alphabet = "".join(sorted(set(payload))) if payload else "ABCDE"
    vectors = {
        "payload256": payload,
        "selector256": selector,
        "planted256": PLANTED_PLAINTEXT,
        "reversed_payload": payload[::-1],
        "constant256": "A" * 256,
        "random211": "".join(rng.choice(alphabet) for _ in range(211)),
        "random100": "".join(rng.choice(alphabet) for _ in range(100)),
    }
    round_trips = {}
    all_ok = True
    for name, vec in vectors.items():
        perm = columnar_permutation(len(vec))
        inv = [0] * len(vec)
        for i, p in enumerate(perm):
            inv[p] = i
        checks = {
            "perm_is_bijection": sorted(perm) == list(range(len(vec))),
            "inv_inverts_perm": all(inv[perm[i]] == i for i in range(len(vec))),
            "decode_encode_round_trip": columnar_decode(columnar_encode(vec)) == vec,
            "encode_decode_round_trip": columnar_encode(columnar_decode(vec)) == vec,
            "encode_matches_perm": all(
                columnar_encode(vec)[perm[i]] == vec[i] for i in range(len(vec))),
            "bag_preserved": Counter(columnar_encode(vec)) == Counter(vec),
        }
        checks["pass"] = all(checks.values())
        all_ok = all_ok and checks["pass"]
        round_trips[name] = checks
    out["inverse"] = {"vectors": round_trips, "pass": all_ok}
    out["pass"] = bool(out["planted"]["pass"] and all_ok)
    return out


# ---------------------------------------------------------------------------
# (c) 16-column row statistic (072) + selector-preserving shuffle null.
# ---------------------------------------------------------------------------

def row_statistic(values: list[str], width: int = 16) -> float:
    """Pearson chi-square of the (position//width) x letter contingency table.

    Mirrors 072 order_audit.py: expected = row_total * col_total / total,
    empty rows/columns dropped before scoring.
    """
    alphabet = sorted(set(values))
    col_of = {ch: j for j, ch in enumerate(alphabet)}
    n_rows = (len(values) + width - 1) // width
    table = [[0] * len(alphabet) for _ in range(n_rows)]
    for i, ch in enumerate(values):
        table[i // width][col_of[ch]] += 1
    table = [r for r in table if sum(r) > 0]
    keep = [j for j in range(len(alphabet)) if sum(r[j] for r in table) > 0]
    table = [[r[j] for j in keep] for r in table]
    total = sum(sum(r) for r in table)
    row_tot = [sum(r) for r in table]
    col_tot = [sum(r[j] for r in table) for j in range(len(keep))]
    stat = 0.0
    for i, row in enumerate(table):
        for j, obs in enumerate(row):
            exp = row_tot[i] * col_tot[j] / total
            if exp > 0:
                stat += (obs - exp) ** 2 / exp
    return stat


def selector_letter_table(payload: list[str], selector: list[str]):
    classes = sorted(set(selector))
    letters = sorted(set(payload))
    return [[sum(1 for p, s in zip(payload, selector) if s == c and p == ch)
             for ch in letters] for c in classes]


def selector_preserving_shuffle(payload: list[str], selector: list[str],
                                rng: random.Random) -> list[str]:
    """Shuffle payload letters only within positions of the same selector."""
    out = list(payload)
    by_class: dict[str, list[int]] = {}
    for i, s in enumerate(selector):
        by_class.setdefault(s, []).append(i)
    for positions in by_class.values():
        letters = [payload[i] for i in positions]
        rng.shuffle(letters)
        for i, ch in zip(positions, letters):
            out[i] = ch
    return out


def shuffle_null(payload: str, selector: str, trials: int = SCREENING_TRIALS) -> dict:
    values = list(payload)
    sels = list(selector)
    observed = row_statistic(values)
    reference_table = selector_letter_table(values, sels)
    rng = random.Random(SEED)
    exceedances = 0
    total = 0.0
    total_sq = 0.0
    invariance_ok = True
    for trial in range(trials):
        shuffled = selector_preserving_shuffle(values, sels, rng)
        if trial < 10:
            if selector_letter_table(shuffled, sels) != reference_table:
                invariance_ok = False
        stat = row_statistic(shuffled)
        if stat >= observed - 1e-10:
            exceedances += 1
        total += stat
        total_sq += stat * stat
    mean = total / trials if trials else 0.0
    var = max(0.0, total_sq / trials - mean * mean) if trials else 0.0
    p_mc = (exceedances + 1) / (trials + 1)
    return {
        "statistic": "16-column row chi-square (072 order_audit definition)",
        "observed": observed,
        "reference_072_full256": REFERENCE_FULL256_ROW_STATISTIC,
        "observed_matches_072_reference_rel_tol_1e-9": bool(
            abs(observed - REFERENCE_FULL256_ROW_STATISTIC)
            <= 1e-9 * abs(REFERENCE_FULL256_ROW_STATISTIC)),
        "null": "selector-preserving (within B/C/D/E class) shuffle",
        "seed": SEED,
        "trials_run_screening": trials,
        "trials_declared_for_judging": DESIGN_TRIALS,
        "trials_standard_072": STANDARD_072_TRIALS,
        "note": ("Screening null only: 2000 trials resolve p to ~5e-4. "
                 "A09.md declares 10000 trials for judging; 072's standard "
                 "is 100000. Do not report this as either."),
        "exceedances": exceedances,
        "p_mc": p_mc,
        "p_mc_standard_error": math.sqrt(p_mc * (1 - p_mc) / (trials + 1)),
        "null_mean": mean,
        "null_sd": math.sqrt(var),
        "selector_letter_table_invariant_first_10_trials": invariance_ok,
    }


# ---------------------------------------------------------------------------
# (d) Pre-registered structured-plaintext scorer (threshold in A09.md:
# coverage >= 0.65 over >= 128 contiguous chars, above 100 shuffle maxima,
# no char > 25%). The scorer itself lives here so every agent is scored by
# exactly the same code.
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
# Oracle controls + main report.
# ---------------------------------------------------------------------------

def oracle_controls(payload: str) -> dict:
    out: dict = {}
    derived1 = {name: privkey_to_address(KEY1_HEX, compressed=(name == "compressed"))
                for name in ("compressed", "uncompressed")}
    out["positive_control_key1"] = {
        "derived": derived1,
        "expected": KEY1_ADDRESSES,
        "pass": derived1 == KEY1_ADDRESSES,
    }
    dummy_hex = hashlib.sha256(payload.encode()).hexdigest()
    dummy_scalar_valid = 0 < int(dummy_hex, 16) < N
    dummy_addrs = [privkey_to_address(dummy_hex, compressed=c)
                   for c in (True, False)]
    out["negative_control_dummy_sha256_of_payload"] = {
        "candidate_sha256_recorded_not_raw": dummy_hex,
        "scalar_in_range": dummy_scalar_valid,
        "derived_addresses": dummy_addrs,
        "matches_any_target": any(a in TARGETS for a in dummy_addrs),
        "pass": dummy_scalar_valid and not any(a in TARGETS for a in dummy_addrs),
    }
    out["targets"] = TARGETS
    out["pass"] = bool(out["positive_control_key1"]["pass"]
                       and out["negative_control_dummy_sha256_of_payload"]["pass"])
    return out


def main() -> int:
    report: dict = {
        "agent": "A09",
        "experiment": "073-positional-decoder-2026-11-29",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source": str(ORDER_REPORT.relative_to(ROOT)),
        "errors": [],
    }
    payload = ""
    selector = ""
    try:
        data = json.loads(ORDER_REPORT.read_text())
        payload = data.get("payload", "")
        selector = data.get("selector", "")
        report["primary_sha256"] = data.get("primary_sha256")
    except Exception as exc:  # recorded, not raised: CI must get a report
        report["errors"].append(f"loading order_report.json failed: {exc!r}")

    report["input_integrity"] = {
        "payload_length": len(payload),
        "selector_length": len(selector),
        "payload_length_is_256": len(payload) == 256,
        "selector_length_is_256": len(selector) == 256,
        "selector_alphabet_is_BCDE": set(selector) == set("BCDE"),
        "payload_sha256": hashlib.sha256(payload.encode()).hexdigest() if payload else None,
        "selector_sha256": hashlib.sha256(selector.encode()).hexdigest() if selector else None,
    }
    report["input_integrity"]["pass"] = all(
        report["input_integrity"][k] for k in (
            "payload_length_is_256", "selector_length_is_256",
            "selector_alphabet_is_BCDE"))

    sections = {}
    for name, fn in (
        ("planted_and_inverse", lambda: planted_and_inverse_checks(payload, selector)),
        ("shuffle_null", lambda: shuffle_null(payload, selector)),
        ("oracle_controls", lambda: oracle_controls(payload)),
        ("payload_structured_score_reference_only",
         lambda: structured_score(payload)),
    ):
        try:
            sections[name] = fn()
        except Exception as exc:  # recorded, not raised
            sections[name] = {"pass": False, "error": repr(exc)}
            report["errors"].append(f"{name} failed: {exc!r}")
    report.update(sections)
    report["overall_controls_pass"] = bool(
        report["input_integrity"]["pass"]
        and sections.get("planted_and_inverse", {}).get("pass")
        and sections.get("oracle_controls", {}).get("pass")
        and sections.get("shuffle_null", {}).get(
            "selector_letter_table_invariant_first_10_trials"))

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n")

    planted = sections.get("planted_and_inverse", {})
    null = sections.get("shuffle_null", {})
    oracle = sections.get("oracle_controls", {})
    print(
        "A09 controls: integrity={integ} planted={planted} inverse={inv} "
        "oracle={oracle} row_stat={stat} screening_null_p={p} "
        "(trials={n}, seed={seed}) overall={overall} -> {path}".format(
            integ=report["input_integrity"]["pass"],
            planted=planted.get("planted", {}).get("pass"),
            inv=planted.get("inverse", {}).get("pass"),
            oracle=oracle.get("pass"),
            stat=(round(null["observed"], 4) if "observed" in null else None),
            p=(round(null["p_mc"], 6) if "p_mc" in null else None),
            n=SCREENING_TRIALS, seed=SEED,
            overall=report["overall_controls_pass"],
            path=RESULTS_PATH))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
