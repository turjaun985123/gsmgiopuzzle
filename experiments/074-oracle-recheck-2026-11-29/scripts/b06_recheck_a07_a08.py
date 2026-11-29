"""B06 (Batch 002 / Experiment 074): verified-oracle recheck of A07 + A08.

Regenerates EXACTLY the Batch 001 material families of:

  * A07 digitstreams (experiments/073-.../scripts/a07_digitstreams.py):
    2 streams (LEAD91 = compact[0:91], TAIL570 = compact[195:765]) x
    2 mappings (a1, square106) x 3 rules (mod26-add, xor-ascii,
    interleave-full) = 12 materials, scalar = sha256(material).
    A07's loud cross-checks against
    experiments/sal_final_search/sal_regions.json are kept verbatim.

  * A08 half-split (experiments/073-.../scripts/a08_halfsplit.py):
    46 labelled streams -> 45 distinct streams (content dedup) ->
    54 distinct materials after the script's global sha256-key dedup
    over the two forms sha256(stream) / sha256(reversed stream).
    (073 REPORT.md pre-CI declared "<=92 materials" as an upper bound,
    46 x 2 with no dedup; the 073 CI result JSON settled the exact
    count at 54. See agents/B06.md for the reconciliation.)

Generation logic below is copied byte-identically from the 073 scripts
(do not redesign). The ONLY change versus 073 is the checker: every
material is derived and compared ONLY with the verified oracle from
scripts/oracle_verified.py (this folder, B02), imported via a
__file__-relative sys.path entry. If that module cannot be imported or
exposes no usable address function, a local fallback derivation using
the `cryptography` library's SECP256K1 implementation is used instead
and the report records oracle_source="local-cryptography-fallback"
(the fallback's EC math is the same independent library B01/B02 use;
only hash160/Base58Check encoding is local stdlib code). If the oracle
imports and derives but fails the k=1 positive control, this probe
fails loudly rather than falling back -- a defective verified oracle
must not be masked.

Checks: both prize targets x both serializations (compressed +
uncompressed). Positive control k=1 in both serializations, checked
with the same oracle used for the scan, before any material is checked.

Hit records contain ONLY form + address + serialization (never key
material), per the Batch 001 A10 redaction ruling.

Writes experiments/074-oracle-recheck-2026-11-29/results/
b06_recheck_report.json and prints a one-line summary. No network.
Run only in CI.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # experiments/074-.../scripts/
SCRIPT_DIR = Path(__file__).resolve().parent
PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments/sal_final_search/sal_regions.json"
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
A07_RESULT_073 = (
    ROOT
    / "experiments/073-positional-decoder-2026-11-29/results"
    / "a07_digitstreams_report.json"
)
A08_RESULT_073 = (
    ROOT
    / "experiments/073-positional-decoder-2026-11-29/results"
    / "a08_halfsplit_report.json"
)
OUT = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/results"
    / "b06_recheck_report.json"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
CONTROL_KEY_HEX = "0" * 63 + "1"
CONTROL_ADDRESSES = {
    True: "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",   # compressed
    False: "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",  # uncompressed
}
SECP256K1_N = (
    0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
)

# ---------------------------------------------------------------------------
# Verified oracle loading (defensive import + cryptography fallback)
# ---------------------------------------------------------------------------

ORACLE_SOURCE = "unresolved"
ORACLE_DETAIL = ""


def _hash160(data: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(data).digest()).digest()


_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58check(payload: bytes) -> str:
    raw = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        s = _B58_ALPHABET[n % 58] + s
        n //= 58
    pad = len(payload) - len(payload.lstrip(b"\x00"))
    return "1" * pad + s


def _fallback_privkey_to_address(hexkey: str, compressed: bool = True) -> str:
    """Local fallback: EC math from the `cryptography` library SECP256K1."""
    from cryptography.hazmat.primitives.asymmetric import ec

    k = int.from_bytes(bytes.fromhex(hexkey), "big")
    private = ec.derive_private_key(k, ec.SECP256K1())
    numbers = private.public_key().public_numbers()
    x, y = numbers.x, numbers.y
    if compressed:
        pubkey = (b"\x02" if y % 2 == 0 else b"\x03") + x.to_bytes(32, "big")
    else:
        pubkey = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
    return _b58check(b"\x00" + _hash160(pubkey))


_ORACLE_FN_NAMES = (
    "privkey_to_address",
    "derive_address",
    "address_from_privkey",
    "privkey_bytes_to_address",
    "address_from_scalar",
    "scalar_to_address",
    "derive_p2pkh_address",
    "p2pkh_address",
    "address",
)


def _call_patterns(fn, hexkey: str, compressed: bool):
    """Yield candidate callables' results for plausible oracle signatures."""
    key_bytes = bytes.fromhex(hexkey)
    value = int.from_bytes(key_bytes, "big")
    attempts = (
        lambda: fn(hexkey, compressed=compressed),
        lambda: fn(hexkey, compressed),
        lambda: fn(key_bytes, compressed=compressed),
        lambda: fn(key_bytes, compressed),
        lambda: fn(value, compressed=compressed),
        lambda: fn(value, compressed),
    )
    for attempt in attempts:
        try:
            result = attempt()
        except Exception:
            continue
        if isinstance(result, str) and result.startswith("1") and 26 <= len(result) <= 35:
            yield result
            return


def _resolve_oracle_callable(module):
    """Find a usable address function on the oracle module (or its class)."""
    holders = [module]
    for class_name in ("VerifiedOracle", "Oracle"):
        cls = getattr(module, class_name, None)
        if isinstance(cls, type):
            try:
                holders.append(cls())
            except Exception:
                pass
    for holder in holders:
        for name in _ORACLE_FN_NAMES:
            fn = getattr(holder, name, None)
            if callable(fn):
                # Probe with the k=1 control key; first signature pattern
                # that yields a plausible address wins.
                for result in _call_patterns(fn, CONTROL_KEY_HEX, True):
                    pattern_holder = {"fn": fn, "name": name}

                    def derive(hexkey: str, compressed: bool = True,
                               _fn=fn, _holder=pattern_holder):
                        for res in _call_patterns(_fn, hexkey, compressed):
                            return res
                        raise SystemExit(
                            "B06 FATAL: oracle function "
                            f"{_holder['name']} stopped returning addresses"
                        )

                    return derive, name
    return None, None


def load_oracle():
    """Return derive(hexkey, compressed) using ONLY the verified oracle,
    or the local cryptography fallback if the oracle is unusable."""
    global ORACLE_SOURCE, ORACLE_DETAIL
    if str(SCRIPT_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPT_DIR))
    try:
        import oracle_verified
    except Exception as exc:  # module absent / broken import -> fallback
        ORACLE_SOURCE = "local-cryptography-fallback"
        ORACLE_DETAIL = f"oracle_verified import failed: {exc!r}"
        return _fallback_privkey_to_address
    derive, name = _resolve_oracle_callable(oracle_verified)
    if derive is None:
        ORACLE_SOURCE = "local-cryptography-fallback"
        ORACLE_DETAIL = "oracle_verified imported but no usable address function found"
        return _fallback_privkey_to_address
    ORACLE_SOURCE = "oracle_verified"
    ORACLE_DETAIL = f"oracle_verified.{name}"
    return derive


def fail(message: str) -> None:
    raise SystemExit(f"B06 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# A07 generation -- copied byte-identically from a07_digitstreams.py (073),
# except: fail() prefix, and derivation is NOT done here (verified oracle
# only, in main()).
# ---------------------------------------------------------------------------

# Compact-stream slices in the SalPhaseIon textarea (corrected region map,
# discoveries.md #12): LEAD91 [0:91], MID104 [91:195], TAIL570 [195:765].
STREAM_SLICES = {"LEAD91": (0, 91), "TAIL570": (195, 765)}
STREAM_ALPHABET = set("abcdefghi")

MAPPINGS = {
    "a1": {ch: i + 1 for i, ch in enumerate("abcdefghi")},
    "square106": {ch: i for i, ch in enumerate("dbifhcega")},
}


def rederive_digit_streams() -> dict[str, str]:
    """Extract LEAD91/TAIL570 from the primary capture; verify vs registry."""
    if not PRIMARY.is_file():
        fail(f"missing primary capture: {PRIMARY}")
    if not REGIONS.is_file():
        fail(
            "missing authoritative region map "
            f"(experiments/sal_final_search/sal_regions.json): {REGIONS}"
        )
    html = PRIMARY.read_bytes().decode("utf-8", "replace")
    match = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)
    if not match:
        fail("no <textarea> found in primary SalPhaseIon capture")
    compact = "".join(match.group(1).split())
    if len(compact) != 1075:
        fail(f"compact SalPhaseIon stream length {len(compact)} != 1075")

    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    regions = {r["region_id"]: r for r in registry["meta"]["regions"]}

    streams: dict[str, str] = {}
    for name, (start, end) in STREAM_SLICES.items():
        stream = compact[start:end]
        entry = regions.get(name)
        if entry is None:
            fail(f"region {name} absent from sal_regions.json")
        if entry.get("kind") != "digit stream (unsolved)":
            fail(f"region {name} kind is {entry.get('kind')!r}, not a digit stream")
        if len(stream) != end - start or entry.get("length") != len(stream):
            fail(f"{name}: length mismatch (slice {len(stream)}, registry "
                 f"{entry.get('length')})")
        if set(stream) - STREAM_ALPHABET:
            fail(f"{name}: characters outside a-i alphabet")
        if entry.get("raw") != stream:
            fail(f"{name}: primary slice != sal_regions.json raw string")
        if entry.get("sha256") != sha256_hex(stream.encode("ascii")):
            fail(f"{name}: primary slice sha256 != sal_regions.json sha256")
        if (entry.get("token_start"), entry.get("token_end")) != (start, end):
            fail(f"{name}: registry offsets != declared slice {(start, end)}")
        streams[name] = stream
    return streams


def load_payload_selector() -> tuple[str, str, dict]:
    if not ORDER_REPORT.is_file():
        fail(f"missing 072 order report: {ORDER_REPORT}")
    report = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    payload = report.get("payload")
    selector = report.get("selector")
    if not isinstance(payload, str) or len(payload) != 256:
        fail("072 order_report payload is not a 256-char string")
    if not payload.isalpha() or payload.upper() != payload:
        fail("072 order_report payload is not uppercase letters")
    if not isinstance(selector, str) or len(selector) != 256:
        fail("072 order_report selector is not a 256-char string")
    if set(selector) - set("BCDE"):
        fail("072 order_report selector has characters outside B/C/D/E")
    return payload, selector, report


def aligned_digits(digits: list[int], length: int) -> list[int]:
    """Declared length rule: cyclic repeat from position 0, or truncate."""
    if len(digits) >= length:
        return digits[:length]
    repeats = (length + len(digits) - 1) // len(digits)
    return (digits * repeats)[:length]


def mod26_add(payload: str, digits: list[int]) -> bytes:
    key = aligned_digits(digits, len(payload))
    out = "".join(
        chr((ord(ch) - 65 + key[i]) % 26 + 65) for i, ch in enumerate(payload)
    )
    return out.encode("ascii")


def aligned_text(text: str, length: int) -> str:
    """Same declared length rule as aligned_digits, for a digit string."""
    if len(text) >= length:
        return text[:length]
    repeats = (length + len(text) - 1) // len(text)
    return (text * repeats)[:length]


def xor_ascii(payload: str, digit_string: str) -> bytes:
    key_text = aligned_text(digit_string, len(payload))
    return bytes(
        a ^ b for a, b in zip(payload.encode("ascii"), key_text.encode("ascii"))
    )


def interleave_full(payload: str, digit_string: str) -> bytes:
    """Digit-first full-length interleave; remainder appended in order."""
    out: list[str] = []
    for i in range(max(len(digit_string), len(payload))):
        if i < len(digit_string):
            out.append(digit_string[i])
        if i < len(payload):
            out.append(payload[i])
    return "".join(out).encode("ascii")


def build_materials_a07(payload: str, streams: dict[str, str]) -> list[dict]:
    materials: list[dict] = []
    for stream_name in ("LEAD91", "TAIL570"):
        raw = streams[stream_name]
        for mapping_name, mapping in MAPPINGS.items():
            digits = [mapping[ch] for ch in raw]
            digit_string = "".join(str(d) for d in digits)
            combos = {
                "mod26-add": mod26_add(payload, digits),
                "xor-ascii": xor_ascii(payload, digit_string),
                "interleave-full": interleave_full(payload, digit_string),
            }
            for rule, material in combos.items():
                materials.append({
                    "label": f"{stream_name}/{mapping_name}/{rule}",
                    "stream": stream_name,
                    "mapping": mapping_name,
                    "rule": rule,
                    "material_length": len(material),
                    "material_sha256": sha256_hex(material),
                    "material": material,
                })
    return materials


# ---------------------------------------------------------------------------
# A08 generation -- copied byte-identically from a08_halfsplit.py (073),
# except derivation is NOT done here (verified oracle only, in main()).
# ---------------------------------------------------------------------------

def interleave(a: str, b: str) -> str:
    """Strict alternation a0,b0,a1,b1,...; requires len(a) == len(b)."""
    assert len(a) == len(b)
    return "".join(x + y for x, y in zip(a, b))


def interleave_remainder(a: str, b: str) -> str:
    """Alternation a0,b0,...; once one side is exhausted, append the
    remainder of the other in its existing order."""
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return "".join(out)


def variants(seq: str) -> tuple[tuple[str, str], ...]:
    return (("", seq), ("rev", seq[::-1]))


def build_streams(payload: str, selector: str) -> dict[str, str]:
    first, last = payload[:128], payload[128:]
    even_pos, odd_pos = payload[0::2], payload[1::2]
    bc = "".join(c for c, s in zip(payload, selector) if s in "BC")
    de = "".join(c for c, s in zip(payload, selector) if s in "DE")
    assert len(first) == len(last) == len(even_pos) == len(odd_pos) == 128
    assert len(bc) + len(de) == 256

    streams: dict[str, str] = {}
    # A: half interleave, both orders, halves independently reversed.
    for ln, lv in variants(last):
        for fn, fv in variants(first):
            streams[f"A_IL_F{fn}_L{ln}"] = interleave(fv, lv)
            streams[f"A_IL_L{ln}_F{fn}"] = interleave(lv, fv)
    # B: half concat / half-swap, both orders, halves independently
    # reversed; the identity concat(F, L) == payload is excluded below.
    for ln, lv in variants(last):
        for fn, fv in variants(first):
            streams[f"B_CAT_F{fn}_L{ln}"] = fv + lv
            streams[f"B_CAT_L{ln}_F{fn}"] = lv + fv
    # C: odd/even interleave, both orders, parts independently reversed;
    # the identity IL(E, O) == payload is excluded below.
    for on, ov in variants(odd_pos):
        for en, ev in variants(even_pos):
            streams[f"C_IL_E{en}_O{on}"] = interleave(ev, ov)
            streams[f"C_IL_O{on}_E{en}"] = interleave(ov, ev)
    # D: odd/even concat, both orders, parts independently reversed.
    for on, ov in variants(odd_pos):
        for en, ev in variants(even_pos):
            streams[f"D_CAT_E{en}_O{on}"] = ev + ov
            streams[f"D_CAT_O{on}_E{en}"] = ov + ev
    # E: selector partition BC vs DE, concat and remainder-interleave,
    # both orders, parts independently reversed.
    for dn, dv in variants(de):
        for bn, bv in variants(bc):
            streams[f"E_CAT_BC{bn}_DE{dn}"] = bv + dv
            streams[f"E_CAT_DE{dn}_BC{bn}"] = dv + bv
            streams[f"E_IL_BC{bn}_DE{dn}"] = interleave_remainder(bv, dv)
            streams[f"E_IL_DE{dn}_BC{bn}"] = interleave_remainder(dv, bv)

    # Identity exclusions (exhausted / not new): payload itself.
    streams.pop("B_CAT_F_L", None)
    streams.pop("C_IL_E_O", None)
    assert payload not in streams.values()
    return streams


def build_materials_a08(payload: str, selector: str):
    """Replicates a08_halfsplit.py's stream + material dedup exactly.

    Returns (labelled_count, distinct_stream_entries, materials) where
    materials maps scalar hex -> {material_sha256, form, stream_sha256}
    with the 073 script's setdefault (first-form-wins) semantics.
    """
    streams = build_streams(payload, selector)
    for name, stream in streams.items():
        assert len(stream) == 256, name
        assert sorted(stream) == sorted(payload), name

    # Deduplicate streams by content; materials deduplicated globally.
    distinct: dict[str, dict] = {}
    for name, stream in streams.items():
        digest = sha256_hex(stream.encode("ascii"))
        entry = distinct.setdefault(
            digest, {"stream_sha256": digest, "names": [], "length": 256}
        )
        entry["names"].append(name)

    materials: dict[str, dict] = {}
    for entry in distinct.values():
        stream = next(
            s for s in streams.values()
            if sha256_hex(s.encode("ascii")) == entry["stream_sha256"]
        )
        for form, text in (
            ("sha256(stream)", stream),
            ("sha256(reversed_stream)", stream[::-1]),
        ):
            key = hashlib.sha256(text.encode("ascii")).digest()
            materials.setdefault(
                key.hex(),
                {
                    "material_sha256": key.hex(),
                    "form": form,
                    "stream_sha256": entry["stream_sha256"],
                },
            )
    return len(streams), distinct, materials


# ---------------------------------------------------------------------------
# Verified-oracle checking (the only derivation path in this probe)
# ---------------------------------------------------------------------------

def check_scalar(derive, scalar: bytes, form: str, hits: list) -> int:
    """Derive both serializations with the verified oracle; compare to
    both targets. Returns the number of target comparisons made.
    Hit records carry ONLY form + address + serialization."""
    value = int.from_bytes(scalar, "big")
    if not 0 < value < SECP256K1_N:
        return 0
    checks = 0
    for compressed in (True, False):
        address = derive(scalar.hex(), compressed=compressed)
        style = "compressed" if compressed else "uncompressed"
        for target in TARGETS:
            checks += 1
            if address == target:
                hits.append({
                    "form": form,
                    "address": address,
                    "serialization": style,
                })
    return checks


def crosscheck_073(material_hashes: set, result_path: Path, key_path: tuple,
                   label: str) -> str:
    """If the committed 073 CI result exists, the regenerated material
    hash set must equal it exactly; fail loudly on any disagreement."""
    if not result_path.is_file():
        return "073 result not present; cross-check skipped"
    data = json.loads(result_path.read_text(encoding="utf-8"))
    node = data
    for key in key_path:
        node = node[key]
    expected = {entry["material_sha256"] for entry in node}
    if expected != material_hashes:
        fail(
            f"{label}: regenerated material hash set != 073 CI result "
            f"(regenerated {len(material_hashes)}, 073 {len(expected)})"
        )
    return f"match ({len(expected)} material hashes)"


def main() -> int:
    derive = load_oracle()

    # Positive control first: key = 1 must reproduce both known addresses
    # under the SAME oracle used for the scan. A wrong (not merely
    # unusable) oracle fails loudly here; no silent fallback.
    for compressed, expected in CONTROL_ADDRESSES.items():
        got = derive(CONTROL_KEY_HEX, compressed=compressed)
        if got != expected:
            fail(
                f"positive control failed (compressed={compressed}, "
                f"oracle_source={ORACLE_SOURCE}): {got} != {expected}"
            )

    payload, selector, order_report = load_payload_selector()

    # --- Family A07 (digitstreams) ---
    streams = rederive_digit_streams()
    a07_materials = build_materials_a07(payload, streams)
    a07_hits: list = []
    a07_checks = 0
    a07_records = []
    for item in a07_materials:
        scalar = hashlib.sha256(item["material"]).digest()
        a07_checks += check_scalar(derive, scalar, item["label"], a07_hits)
        a07_records.append({
            "label": item["label"],
            "stream": item["stream"],
            "mapping": item["mapping"],
            "rule": item["rule"],
            "material_length": item["material_length"],
            "material_sha256": item["material_sha256"],
            "valid_scalar": 0 < int.from_bytes(scalar, "big") < SECP256K1_N,
        })
    a07_cross = crosscheck_073(
        {r["material_sha256"] for r in a07_records},
        A07_RESULT_073, ("records",), "A07",
    )

    # --- Family A08 (half-split) ---
    labelled, distinct, a08_materials = build_materials_a08(payload, selector)
    a08_hits: list = []
    a08_checks = 0
    for scalar_hex, record in a08_materials.items():
        a08_checks += check_scalar(
            derive, bytes.fromhex(scalar_hex), record["form"], a08_hits
        )
    a08_cross = crosscheck_073(
        set(a08_materials.keys()),
        A08_RESULT_073, ("materials",), "A08",
    )

    bc_len = sum(1 for s in selector if s in "BC")
    report = {
        "experiment": "074-oracle-recheck-2026-11-29",
        "agent": "B06",
        "assignment": "Verified-oracle recheck of A07 digitstreams + "
                      "A08 half-split families from Batch 001 (073)",
        "oracle": {
            "source": ORACLE_SOURCE,
            "detail": ORACLE_DETAIL,
            "note": "All derivations in this probe use this oracle only; "
                    "the 073 stdlib derive_address.py is never called. "
                    "Fallback (if source=local-cryptography-fallback) is "
                    "the cryptography library's SECP256K1 EC math with "
                    "local stdlib hash160/Base58Check encoding.",
        },
        "targets": list(TARGETS),
        "serializations": ["compressed", "uncompressed"],
        "positive_control": {
            "key": "1",
            "compressed": CONTROL_ADDRESSES[True],
            "uncompressed": CONTROL_ADDRESSES[False],
            "status": "PASS",
        },
        "sources": {
            "primary_capture": "raw/web/live/salphaseion/response.bin",
            "region_map": "experiments/sal_final_search/sal_regions.json",
            "order_report": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
            "primary_sha256_field_in_072_report": order_report.get("primary_sha256"),
        },
        "families": {
            "A07_digitstreams": {
                "digit_streams": {
                    name: {
                        "compact_slice": list(STREAM_SLICES[name]),
                        "length": len(raw),
                        "raw_sha256": sha256_hex(raw.encode("ascii")),
                    }
                    for name, raw in streams.items()
                },
                "counts": {
                    "streams": len(streams),
                    "mappings": len(MAPPINGS),
                    "rules": 3,
                    "materials": len(a07_materials),
                    "address_checks": a07_checks,
                    "hits": len(a07_hits),
                },
                "crosscheck_vs_073_ci_result": a07_cross,
                "records": a07_records,
                "hits": a07_hits,
            },
            "A08_halfsplit": {
                "partition_sizes": {"BC": bc_len, "DE": 256 - bc_len},
                "counts": {
                    "labelled_streams": labelled,
                    "distinct_streams": len(distinct),
                    "materials": len(a08_materials),
                    "address_checks": a08_checks,
                    "hits": len(a08_hits),
                },
                "count_reconciliation": (
                    "073 REPORT.md pre-CI declared '<=92 materials' "
                    "(46 labelled x 2 forms, no dedup, upper bound). "
                    "The 073 script deduplicates streams by content "
                    "(46 labelled -> 45 distinct; B_CAT_Lrev_Frev == "
                    "C_IL_Orev_Erev) and materials globally by sha256 "
                    "key (90 form insertions -> 54 distinct), which "
                    "the 073 CI result confirmed exactly: 54 materials. "
                    "This recheck regenerates and rechecks those 54."
                ),
                "crosscheck_vs_073_ci_result": a08_cross,
                "streams": sorted(
                    distinct.values(), key=lambda e: e["names"][0]
                ),
                "materials": sorted(
                    a08_materials.values(),
                    key=lambda m: m["material_sha256"],
                ),
                "hits": a08_hits,
            },
        },
        "totals": {
            "materials": len(a07_materials) + len(a08_materials),
            "address_checks": a07_checks + a08_checks,
            "hits": len(a07_hits) + len(a08_hits),
        },
        "hits": a07_hits + a08_hits,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"B06 recheck A07+A08: A07 {len(a07_materials)} materials/"
        f"{a07_checks} checks/{len(a07_hits)} hit(s), "
        f"A08 {labelled} labelled/{len(distinct)} distinct/"
        f"{len(a08_materials)} materials/{a08_checks} checks/"
        f"{len(a08_hits)} hit(s), oracle={ORACLE_SOURCE}, "
        f"control PASS -> {OUT.relative_to(ROOT)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
