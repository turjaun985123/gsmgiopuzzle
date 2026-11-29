"""A07 (Batch 001 / Experiment 073): SalPhaseIon digit streams vs even256.

Re-derives the two final-page digit streams (LEAD91, TAIL570) byte-for-byte
from the saved primary capture, cross-checks them against the authoritative
in-repo region map (experiments/sal_final_search/sal_regions.json), and
applies three pre-declared positional combinations against the even256
payload from the 072 order report:

  1. mod26-add        digit keystream added mod 26 to payload letters
  2. xor-ascii        digit ASCII bytes XOR payload ASCII bytes
  3. interleave-full  full-length digit/letter interleave -> sha256 material

Alignment is position 0 only. Length rule (declared, single): a digit
keystream shorter than the 256-char payload is repeated cyclically from
position 0 (period = stream length); a longer one is truncated to 256.
No fitted offsets, no extra masks, no HD paths.

Digit mappings (both declared in-repo; no primary source selects one for
positional use, so both are tested and neither is fitted):
  a1        a=1..i=9            (scripts/analyze_salphaseion.py legacy map)
  square106 DBIFHCEGA rank 0-8  (Issue #106 square convention, discoveries #12)

Every material's candidate scalar is sha256(material), derived to a P2PKH
address with the pure-Python code in scripts/derive_address.py (stdlib only)
and compared against both prize targets in both serializations.

Fails loudly (SystemExit, non-zero) if the primary capture, the 072 order
report, or sal_regions.json is absent, or if any length / alphabet /
raw-string / SHA-256 cross-check disagrees, or if the positive control
(private key = 1) does not reproduce its two known addresses.

Writes experiments/073-positional-decoder-2026-11-29/results/
a07_digitstreams_report.json (hashes/counts/derived addresses only; a scalar
is recorded only for an exact prize hit) and prints a one-line summary.
No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # coordinator fix 2026-11-29: script lives in experiments/073-.../scripts/
PRIMARY = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments/sal_final_search/sal_regions.json"
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
OUT = (
    ROOT
    / "experiments/073-positional-decoder-2026-11-29/results"
    / "a07_digitstreams_report.json"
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

# Compact-stream slices in the SalPhaseIon textarea (corrected region map,
# discoveries.md #12): LEAD91 [0:91], MID104 [91:195], TAIL570 [195:765].
STREAM_SLICES = {"LEAD91": (0, 91), "TAIL570": (195, 765)}
STREAM_ALPHABET = set("abcdefghi")

MAPPINGS = {
    "a1": {ch: i + 1 for i, ch in enumerate("abcdefghi")},
    "square106": {ch: i for i, ch in enumerate("dbifhcega")},
}


def fail(message: str) -> None:
    raise SystemExit(f"A07 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_derive_address():
    path = ROOT / "scripts" / "derive_address.py"  # coordinator fix: repo-root scripts/
    if not path.is_file():
        fail(f"missing derivation module: {path}")
    spec = importlib.util.spec_from_file_location("derive_address", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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


def build_materials(payload: str, streams: dict[str, str]) -> list[dict]:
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


def main() -> int:
    derive = load_derive_address()

    # Positive control first: key = 1 must reproduce both known addresses.
    for compressed, expected in CONTROL_ADDRESSES.items():
        got = derive.privkey_to_address(CONTROL_KEY_HEX, compressed=compressed)
        if got != expected:
            fail(
                f"positive control failed (compressed={compressed}): "
                f"{got} != {expected}"
            )

    streams = rederive_digit_streams()
    payload, selector, order_report = load_payload_selector()
    materials = build_materials(payload, streams)

    records = []
    hits = []
    checks = 0
    for item in materials:
        scalar = hashlib.sha256(item["material"]).digest()
        value = int.from_bytes(scalar, "big")
        record = {k: v for k, v in item.items() if k != "material"}
        record["valid_scalar"] = 0 < value < SECP256K1_N
        record["addresses"] = {}
        if record["valid_scalar"]:
            for compressed in (True, False):
                address = derive.privkey_to_address(
                    scalar.hex(), compressed=compressed
                )
                style = "compressed" if compressed else "uncompressed"
                record["addresses"][style] = address
                for target in TARGETS:
                    checks += 1
                    if address == target:
                        hit = {
                            "label": item["label"],
                            "target": target,
                            "serialization": style,
                            "scalar_hex": scalar.hex(),
                        }
                        hits.append(hit)
        records.append(record)

    report = {
        "experiment": "073-positional-decoder-2026-11-29",
        "agent": "A07",
        "assignment": "SalPhaseIon digit streams positional combination vs even256",
        "sources": {
            "primary_capture": "raw/web/live/salphaseion/response.bin",
            "primary_sha256_field_in_072_report": order_report.get("primary_sha256"),
            "region_map": "experiments/sal_final_search/sal_regions.json",
            "order_report": "experiments/072-prime-bit-selector-2026-10-14/order_report.json",
            "payload_length": len(payload),
            "payload_sha256": sha256_hex(payload.encode("ascii")),
            "selector_length": len(selector),
            "selector_sha256": sha256_hex(selector.encode("ascii")),
            "selector_role": "loaded and validated only; no role in combinations",
        },
        "digit_streams": {
            name: {
                "compact_slice": list(STREAM_SLICES[name]),
                "length": len(raw),
                "raw_sha256": sha256_hex(raw.encode("ascii")),
                "digit_sha256": {
                    mapping_name: sha256_hex(
                        "".join(str(mapping[ch]) for ch in raw).encode("ascii")
                    )
                    for mapping_name, mapping in MAPPINGS.items()
                },
            }
            for name, raw in streams.items()
        },
        "declared_rules": {
            "alignment": "position 0 only; no fitted offsets",
            "length_rule": "keystream shorter than 256 repeats cyclically from "
                           "position 0 (period = stream length); longer is "
                           "truncated to 256",
            "rules": ["mod26-add", "xor-ascii", "interleave-full"],
            "mappings": sorted(MAPPINGS),
            "scalar_form": "sha256(material) for every material",
        },
        "targets": list(TARGETS),
        "serializations": ["compressed", "uncompressed"],
        "positive_control": {
            "key": "1",
            "compressed": CONTROL_ADDRESSES[True],
            "uncompressed": CONTROL_ADDRESSES[False],
            "status": "PASS",
        },
        "counts": {
            "streams": len(streams),
            "mappings": len(MAPPINGS),
            "rules": 3,
            "materials": len(materials),
            "address_checks": checks,
            "hits": len(hits),
        },
        "records": records,
        "hits": hits,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"A07 digitstreams: {len(materials)} materials, {checks} address "
        f"checks, {len(hits)} hit(s); report -> {OUT.relative_to(ROOT)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
