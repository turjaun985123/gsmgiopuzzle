"""B04 (Batch 002 / Experiment 074): verified-oracle recheck of A04.

Regenerates EXACTLY the A04 selector-shift family from Batch 001 /
Experiment 073 (``scripts/a04_selector_shift.py``):

  Family S: selector-only shifts, 3 declared maps x 2 ops        =  6
  Family W: 5 primary words x 3 stream modes x 3 formulas        = 45
  Family C: 5 primary words x 3 formulas, repeating stream plus
            selector rank shift added to the key-stream          = 15
  Total variants                                                 = 66

Per output (256-letter string): materials are sha256(output) and
sha256(reversed output) -- 132 materials, 528 derivations
(2 targets x 2 serializations per material). The variant-generation,
scoring and material logic below is copied byte-identically in
behaviour from the 073 script -- do not redesign it here.

The ONLY change versus 073: every address check is performed with the
verified oracle from ``oracle_verified.py`` in this same directory
(B02, Batch 002), imported via a ``__file__``-relative ``sys.path``
insertion. The 073 stdlib EC derivation is NOT used for checking.

Defensive import: B02's exact function names were not yet fixed when
this probe was written, so the adapter below probes a list of
plausible oracle entry points and call signatures. If
``oracle_verified`` cannot be imported, or none of its entry points
can be called, this probe falls back to a LOCAL derivation built
directly on the ``cryptography`` library's SECP256K1 implementation
(``ec.derive_private_key``) -- the same independent implementation
the verified oracle is specified to use -- and records which source
was used in the report (``oracle.source``). If ``cryptography`` is
also unavailable, the stdlib EC code copied from 073 is used as a
last resort and the source string says so explicitly.

Pre-registered plaintext scoring (unchanged from A04): English
digraph count over a fixed set of 30 digraphs, plus vowel ratio.
Sustained-plaintext score gate: digraph_count >= 40 AND
0.35 <= vowel_ratio <= 0.50. A score-gate pass alone is not a
solution (PROTOCOL gate 2 also needs a planted/inverse control).

On a hit, ONLY the form (variant id + material label), the matched
address and the serialization are recorded -- never key material.

Pure Python, no network. Runs only in CI.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

# --------------------------------------------------------------------------
# Locations (resolved relative to this file; no absolute paths)
# --------------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent           # 074-.../scripts
EXP_DIR = Path(__file__).resolve().parents[1]          # 074-...
REPO_ROOT = Path(__file__).resolve().parents[3]        # repo root
ORDER_REPORT = (
    REPO_ROOT
    / "experiments"
    / "072-prime-bit-selector-2026-10-14"
    / "order_report.json"
)
REPORT_OUT = EXP_DIR / "results" / "b04_recheck_report.json"

# --------------------------------------------------------------------------
# Fixed constants (declared in agents/A04.md; copied from the 073 script)
# --------------------------------------------------------------------------

TARGETS = [
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
]

CONTROL_KEY_INT = 1
CONTROL_ADDRESSES = {
    "compressed": "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    "uncompressed": "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}

SELECTOR_MAPS = {
    "rank": {"B": 0, "C": 1, "D": 2, "E": 3},
    "letter_value": {"B": 1, "C": 2, "D": 3, "E": 4},
    "prime": {"B": 2, "C": 3, "D": 5, "E": 7},
}
SELECTOR_OPS = ["add", "sub"]

KEY_WORDS = ["LEAD", "BTCSEED", "SHAKMODEST", "CAUSALITY", "THESEEDISPLANTED"]
STREAM_MODES = ["repeating", "autokey_plaintext", "autokey_output"]
FORMULAS = ["vigenere_add", "beaufort", "variant_beaufort"]

ENGLISH_DIGRAPHS = {
    "TH", "HE", "IN", "ER", "AN", "RE", "ON", "AT", "EN", "ND",
    "TI", "ES", "OR", "TE", "OF", "ED", "IS", "IT", "AL", "AR",
    "ST", "TO", "NT", "NG", "SE", "HA", "AS", "OU", "IO", "LE",
}
VOWELS = set("AEIOU")
DIGRAPH_GATE_MIN = 40
VOWEL_RATIO_GATE_MIN = 0.35
VOWEL_RATIO_GATE_MAX = 0.50

EXPECTED_COUNTS = {
    "family_S": 6,
    "family_W": 45,
    "family_C": 15,
    "variants_total": 66,
    "materials_total": 132,
    "derivations_total": 528,
}

# --------------------------------------------------------------------------
# Verified oracle (B02) -- defensive import + local fallbacks
#
# Only the hash160 / Base58Check helpers and (last-resort) stdlib EC
# code below are copied from the 073 script / scripts/derive_address.py;
# they are used ONLY by the local fallbacks, never when the verified
# oracle module supplies a callable address function.
# --------------------------------------------------------------------------

N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


def b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = ALPHABET[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


def _local_cryptography_address(key_bytes: bytes, compressed: bool = True) -> str:
    """Fallback derivation via the `cryptography` library SECP256K1."""
    from cryptography.hazmat.primitives.asymmetric import ec

    k = int.from_bytes(key_bytes, "big")
    priv = ec.derive_private_key(k, ec.SECP256K1())
    numbers = priv.public_key().public_numbers()
    x, y = numbers.x, numbers.y
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return b58check(b"\x00" + hash160(pubkey))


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


def _local_stdlib_address(key_bytes: bytes, compressed: bool = True) -> str:
    """Last-resort stdlib derivation (073 code) if nothing else works."""
    k = int.from_bytes(key_bytes, "big")
    x, y = _scalar_mult(k)
    if compressed:
        prefix = b"\x02" if y % 2 == 0 else b"\x03"
        pubkey = prefix + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return b58check(b"\x00" + hash160(pubkey))


# Candidate entry-point names in the verified oracle module, in the
# order they are probed. Each is tried with (key_bytes, compressed)
# style calls first, then with an integer-scalar first argument.
_ORACLE_CANDIDATES = [
    "privkey_bytes_to_address",
    "privkey_to_address",
    "private_key_bytes_to_address",
    "key_bytes_to_address",
    "bytes_to_address",
    "address_from_privkey_bytes",
    "address_from_key_bytes",
    "derive_address_from_bytes",
    "derive_address",
    "scalar_to_address",
    "int_to_address",
    "address_from_scalar",
    "derive",
]


def _load_oracle():
    """Return (callable(key_bytes, compressed) -> address, source str)."""
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    try:
        import oracle_verified
    except Exception as exc:  # module absent / unimportable in this run
        oracle_verified = None
        import_error = f"{type(exc).__name__}: {exc}"
    else:
        import_error = None

    if oracle_verified is not None:
        for name in _ORACLE_CANDIDATES:
            fn = getattr(oracle_verified, name, None)
            if not callable(fn):
                continue

            def make_adapter(func, fname):
                def adapter(key_bytes: bytes, compressed: bool = True) -> str:
                    attempts = [
                        lambda: func(key_bytes, compressed=compressed),
                        lambda: func(key_bytes, compressed),
                        lambda: func(key_bytes),
                        lambda: func(int.from_bytes(key_bytes, "big"),
                                     compressed=compressed),
                        lambda: func(int.from_bytes(key_bytes, "big"),
                                     compressed),
                        lambda: func(int.from_bytes(key_bytes, "big")),
                        lambda: func(key_bytes.hex(), compressed=compressed),
                        lambda: func(key_bytes.hex(), compressed),
                    ]
                    last_type_error = None
                    for attempt in attempts:
                        try:
                            result = attempt()
                        except TypeError as err:
                            last_type_error = err
                            continue
                        if isinstance(result, str):
                            return result
                        raise TypeError(
                            f"oracle {fname} returned non-str {type(result)}"
                        )
                    raise TypeError(
                        f"oracle {fname}: no call signature matched"
                    ) from last_type_error

                return adapter

            return make_adapter(fn, name), f"oracle_verified.{name}"

    # Fallback 1: local `cryptography`-library SECP256K1 derivation
    # (the independent implementation the verified oracle is built on).
    try:
        import cryptography  # noqa: F401

        return (
            _local_cryptography_address,
            "local_cryptography_fallback"
            + (f" (oracle_verified import failed: {import_error})"
               if import_error else " (no callable oracle entry point)"),
        )
    except Exception:
        pass

    # Fallback 2 (last resort): stdlib EC code copied from 073.
    return (
        _local_stdlib_address,
        "local_stdlib_last_resort"
        + (f" (oracle_verified import failed: {import_error})"
           if import_error else ""),
    )


ORACLE_ADDRESS, ORACLE_SOURCE = _load_oracle()


def privkey_bytes_to_address(key_bytes: bytes, compressed: bool = True) -> str:
    """Address derivation used for EVERY check in this recheck."""
    return ORACLE_ADDRESS(key_bytes, compressed=compressed)


def valid_scalar(key_bytes: bytes) -> bool:
    return len(key_bytes) == 32 and 0 < int.from_bytes(key_bytes, "big") < N

# --------------------------------------------------------------------------
# Letter helpers (A0, mod 26) -- copied from the 073 script
# --------------------------------------------------------------------------


def vals(text: str) -> list[int]:
    return [ord(ch) - 65 for ch in text]


def text(values: list[int]) -> str:
    return "".join(chr(65 + (v % 26)) for v in values)


def apply_formula(formula: str, p: int, k: int) -> int:
    if formula == "vigenere_add":
        return (p + k) % 26
    if formula == "beaufort":
        return (k - p) % 26
    if formula == "variant_beaufort":
        return (p - k) % 26
    raise ValueError(f"unknown formula: {formula}")

# --------------------------------------------------------------------------
# Variant construction (deterministic order; IDs V001..V066)
# Copied from the 073 script -- byte-identical generation logic.
# --------------------------------------------------------------------------


def transform_selector(payload_v, selector, map_id, op):
    shifts = SELECTOR_MAPS[map_id]
    out = []
    for i, p in enumerate(payload_v):
        s = shifts[selector[i]]
        out.append((p + s) % 26 if op == "add" else (p - s) % 26)
    return text(out)


def transform_word(payload_v, key_word, stream_mode, formula,
                   selector=None):
    """Word key-stream variant. If selector is given (Family C), the
    stream is repeating and the selector rank shift is added to the
    key-stream value at each position before the formula is applied."""
    key_v = vals(key_word)
    length = len(key_v)
    rank = SELECTOR_MAPS["rank"]
    out_v: list[int] = []
    for i, p in enumerate(payload_v):
        if selector is not None:
            k = (key_v[i % length] + rank[selector[i]]) % 26
        elif stream_mode == "repeating":
            k = key_v[i % length]
        elif stream_mode == "autokey_plaintext":
            k = key_v[i] if i < length else payload_v[i - length]
        elif stream_mode == "autokey_output":
            k = key_v[i] if i < length else out_v[i - length]
        else:
            raise ValueError(f"unknown stream mode: {stream_mode}")
        out_v.append(apply_formula(formula, p, k))
    return text(out_v)


def build_variants(payload, selector):
    payload_v = vals(payload)
    variants = []

    # Family S: V001..V006
    for map_id in ["rank", "letter_value", "prime"]:
        for op in SELECTOR_OPS:
            variants.append({
                "family": "S",
                "params": {"map": map_id, "op": op},
                "output": transform_selector(payload_v, selector, map_id, op),
            })

    # Family W: V007..V051 (key -> stream mode -> formula)
    for key_word in KEY_WORDS:
        for stream_mode in STREAM_MODES:
            for formula in FORMULAS:
                variants.append({
                    "family": "W",
                    "params": {"key": key_word, "stream": stream_mode,
                               "formula": formula},
                    "output": transform_word(payload_v, key_word,
                                             stream_mode, formula),
                })

    # Family C: V052..V066 (key -> formula; repeating + selector rank)
    for key_word in KEY_WORDS:
        for formula in FORMULAS:
            variants.append({
                "family": "C",
                "params": {"key": key_word, "stream": "repeating",
                           "formula": formula,
                           "selector_shift": "rank_added_to_keystream"},
                "output": transform_word(payload_v, key_word, "repeating",
                                         formula, selector=selector),
            })

    for idx, variant in enumerate(variants, start=1):
        variant["variant_id"] = f"V{idx:03d}"
    return variants

# --------------------------------------------------------------------------
# Scoring (pre-registered; copied from the 073 script)
# --------------------------------------------------------------------------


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

# --------------------------------------------------------------------------
# Candidate checking -- verified oracle ONLY
# --------------------------------------------------------------------------


def check_material(material: bytes) -> dict:
    record = {
        "material_fingerprint_sha256": hashlib.sha256(material).hexdigest(),
        "valid_scalar": valid_scalar(material),
        "hits": [],
    }
    if not record["valid_scalar"]:
        return record
    for compressed in (True, False):
        address = privkey_bytes_to_address(material, compressed=compressed)
        if address in TARGETS:
            record["hits"].append({
                "address": address,
                "serialization": "compressed" if compressed else "uncompressed",
            })
    return record


def positive_control() -> dict:
    key_bytes = CONTROL_KEY_INT.to_bytes(32, "big")
    result = {}
    for compressed in (True, False):
        label = "compressed" if compressed else "uncompressed"
        address = privkey_bytes_to_address(key_bytes, compressed=compressed)
        result[label] = {
            "address": address,
            "expected": CONTROL_ADDRESSES[label],
            "match": address == CONTROL_ADDRESSES[label],
        }
    result["pass"] = all(entry["match"] for entry in result.values())
    return result

# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def main() -> int:
    source = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    payload = source["payload"]
    selector = source["selector"]

    assert len(payload) == 256, f"payload length {len(payload)} != 256"
    assert len(selector) == 256, f"selector length {len(selector)} != 256"
    assert all("A" <= ch <= "Z" for ch in payload), "payload not A-Z"
    assert set(selector) <= set("BCDE"), "selector letters outside B/C/D/E"

    control = positive_control()
    assert control["pass"], "positive control FAILED: address oracle broken"

    variants = build_variants(payload, selector)
    counts = {
        "family_S": sum(1 for v in variants if v["family"] == "S"),
        "family_W": sum(1 for v in variants if v["family"] == "W"),
        "family_C": sum(1 for v in variants if v["family"] == "C"),
        "variants_total": len(variants),
        "materials_total": 0,
        "derivations_total": 0,
    }

    records = []
    all_hits = []
    score_gate_passes = []
    for variant in variants:
        output = variant["output"]
        assert len(output) == 256
        score = score_output(output)
        if score["passes_plaintext_score_gate"]:
            score_gate_passes.append(variant["variant_id"])

        materials = {}
        for label, material in [
            ("sha256_output", hashlib.sha256(output.encode("ascii")).digest()),
            ("sha256_reversed_output",
             hashlib.sha256(output[::-1].encode("ascii")).digest()),
        ]:
            checked = check_material(material)
            materials[label] = checked
            counts["materials_total"] += 1
            if checked["valid_scalar"]:
                counts["derivations_total"] += 4  # 2 targets x 2 serializations
            for hit in checked["hits"]:
                # On a hit record ONLY form + address + serialization.
                all_hits.append({
                    "variant_id": variant["variant_id"],
                    "form": label,
                    "address": hit["address"],
                    "serialization": hit["serialization"],
                })

        records.append({
            "variant_id": variant["variant_id"],
            "family": variant["family"],
            "params": variant["params"],
            "output_sha256": hashlib.sha256(
                output.encode("ascii")).hexdigest(),
            "output_length": len(output),
            "score": score,
            "materials": materials,
        })

    assert counts["family_S"] == EXPECTED_COUNTS["family_S"]
    assert counts["family_W"] == EXPECTED_COUNTS["family_W"]
    assert counts["family_C"] == EXPECTED_COUNTS["family_C"]
    assert counts["variants_total"] == EXPECTED_COUNTS["variants_total"]
    assert counts["materials_total"] == EXPECTED_COUNTS["materials_total"]
    # Planned derivations = 528; the realised count drops only if a
    # material is not a valid secp256k1 scalar (recorded per material).
    counts["derivations_planned"] = EXPECTED_COUNTS["derivations_total"]

    report = {
        "experiment": "074-oracle-recheck-2026-11-29",
        "agent": "B04",
        "recheck_of": "A04 (073-positional-decoder-2026-11-29)",
        "method": "selector-shift + primary-word Vigenere/Beaufort/autokey "
                  "(regenerated exactly as in 073; verified-oracle recheck)",
        "oracle": {
            "source": ORACLE_SOURCE,
            "note": "All address checks use oracle_verified.py from this "
                    "experiment's scripts/ directory when importable; "
                    "otherwise the local cryptography-library SECP256K1 "
                    "fallback recorded in 'source' is used. The 073 "
                    "stdlib derivation is never used for checking unless "
                    "the source string says local_stdlib_last_resort.",
        },
        "source": {
            "order_report": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
            "primary_sha256": source.get("primary_sha256"),
            "source_protocol_sha256": source.get("protocol_sha256"),
            "payload_sha256": hashlib.sha256(
                payload.encode("ascii")).hexdigest(),
            "selector_sha256": hashlib.sha256(
                selector.encode("ascii")).hexdigest(),
            "payload_length": len(payload),
            "selector_length": len(selector),
        },
        "targets": TARGETS,
        "positive_control": control,
        "scoring": {
            "digraph_set_size": len(ENGLISH_DIGRAPHS),
            "digraph_gate_min": DIGRAPH_GATE_MIN,
            "vowel_ratio_gate": [VOWEL_RATIO_GATE_MIN, VOWEL_RATIO_GATE_MAX],
            "note": "Score-gate pass alone is not a solution; PROTOCOL "
                    "gate 2 also requires a planted/inverse control.",
        },
        "counts": counts,
        "generated": counts["variants_total"],
        "checked_materials": counts["materials_total"],
        "derivations": counts["derivations_total"],
        "hits": all_hits,
        "plaintext_score_gate_passes": score_gate_passes,
        "variants": records,
    }

    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        "B04 recheck A04 selector-shift: variants={variants} "
        "materials={materials} derivations={derivations} hits={hits} "
        "score_gate_passes={passes} control=PASS oracle={oracle}".format(
            variants=counts["variants_total"],
            materials=counts["materials_total"],
            derivations=counts["derivations_total"],
            hits=len(all_hits),
            passes=len(score_gate_passes),
            oracle=ORACLE_SOURCE,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
