"""A08 (Batch 001 / Exp 073): yin-yang / half-split positional operations.

New forms only (see agents/A08.md for the exhausted-forms exclusion list
covering 070 static maps / raw half scalars, 071 literal/bridge/source
families, and 072 prime bit-selection). Declared operations on the 072
payload (even256) and its aligned B/C/D/E selector:

  A half interleave IL(F,L) / IL(L,F), halves independently reversed  (8)
  B half concat / half-swap, halves independently reversed, no identity (7)
  C odd/even interleave, parts independently reversed, no identity     (7)
  D odd/even concat, parts independently reversed                      (8)
  E selector partition BC vs DE: concat + remainder interleave,
    parts independently reversed, both orders                    (8 + 8)
Total: 46 labelled streams, each length 256, each a permutation of the
payload. Materials per distinct stream: sha256(stream) and
sha256(reversed stream), checked against both prize targets in both
serializations via the pure-stdlib derivation in scripts/derive_address.py.

Payload indices are the original even256 indices; TAIL offsets are never
reset and no 072 diagnostic cut is applied. No network. Not run locally;
verification is CI-only.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]
ORDER_REPORT = (
    REPO_ROOT
    / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
REPORT_PATH = EXP_DIR / "results" / "a08_halfsplit_report.json"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
from derive_address import N, privkey_to_address  # noqa: E402

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
CONTROL_KEY_HEX = (1).to_bytes(32, "big").hex()
CONTROL_ADDRESSES = {
    True: "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH",
    False: "1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm",
}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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


def check_material(key: bytes) -> list[dict]:
    value = int.from_bytes(key, "big")
    if not 0 < value < N:
        return [{"invalid_scalar": True}]
    hits = []
    for compressed in (True, False):
        address = privkey_to_address(key.hex(), compressed=compressed)
        if address in TARGETS:
            hits.append(
                {"target": address, "compressed": compressed}
            )
    return hits


def main() -> int:
    order = json.loads(ORDER_REPORT.read_text())
    payload, selector = order["payload"], order["selector"]
    assert len(payload) == len(selector) == 256
    assert set(selector) <= set("BCDE")

    # Positive control: key = 1, both serializations, before any scan.
    for compressed, expected in CONTROL_ADDRESSES.items():
        got = privkey_to_address(CONTROL_KEY_HEX, compressed=compressed)
        assert got == expected, f"control failed: {got} != {expected}"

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
    matches = []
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
            record = materials.setdefault(
                key.hex(),
                {
                    "material_sha256": key.hex(),
                    "form": form,
                    "stream_sha256": entry["stream_sha256"],
                },
            )
            hits = check_material(key)
            record["hits"] = hits
            if hits and not hits[0].get("invalid_scalar"):
                matches.append({"material_sha256": key.hex(), **hits[0]})

    bc_len = sum(1 for s in selector if s in "BC")
    report = {
        "agent": "A08",
        "experiment": "073-positional-decoder-2026-11-29",
        "source_order_report": str(ORDER_REPORT.relative_to(REPO_ROOT)),
        "source_page_sha256": order.get("primary_sha256"),
        "payload_sha256": sha256_hex(payload.encode("ascii")),
        "selector_sha256": sha256_hex(selector.encode("ascii")),
        "partition_sizes": {"BC": bc_len, "DE": 256 - bc_len},
        "positive_control": "PASS (key=1, compressed+uncompressed)",
        "targets": list(TARGETS),
        "labelled_streams": len(streams),
        "distinct_streams": len(distinct),
        "distinct_materials": len(materials),
        "streams": sorted(distinct.values(), key=lambda e: e["names"][0]),
        "materials": sorted(
            materials.values(), key=lambda m: m["material_sha256"]
        ),
        "matches": matches,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"A08 half-split: {len(streams)} labelled / "
        f"{len(distinct)} distinct streams, {len(materials)} materials, "
        f"control PASS, matches={len(matches)} "
        f"-> {REPORT_PATH.relative_to(REPO_ROOT)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
