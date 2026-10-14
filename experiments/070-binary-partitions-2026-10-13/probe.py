"""Exact 256-bit predicate readings of the primary SalPhaseIon Bifid channel.

Candidate data stays offline. Foreign research code is not executed.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT / "experiments/069-prime-balance-2026-10-13"
sys.path.insert(0, str(PREVIOUS))
import offline_oracle as O
import bifid_audit as B


def inputs() -> dict:
    page = (ROOT / "raw/web/live/salphaseion/response.bin").read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    sq = B.square(key)
    decoded = B.decode(tail, sq)
    assert B.encode(decoded, sq) == tail and decoded.startswith("BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    assert len(payload) == 256 and len(set(payload)) == 23
    assert O.sha(payload.encode()).hex() == "1740b55ba5d224e86f61054bacd7caf90a8cf2c4418535c67d092903c4509f35"
    return dict(page=page, ta=ta, compact=compact, key=key, square=sq,
                decoded=decoded, payload=payload, selector=selector, keep=keep)


def prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, int(n ** .5) + 1))


def orders() -> dict[str, list[int]]:
    # Fixed natural binary ordering choices; no arbitrary position permutation.
    grid = [list(range(r * 16, (r + 1) * 16)) for r in range(16)]
    out = {}
    for transpose in (False, True):
        g = list(map(list, zip(*grid))) if transpose else grid
        for flip_rows in (False, True):
            for flip_cols in (False, True):
                rows = g[::-1] if flip_rows else g
                out[f"transpose{int(transpose)}-rows{int(flip_rows)}-cols{int(flip_cols)}"] = [
                    x for row in rows for x in (row[::-1] if flip_cols else row)]
    out["reverse-each-byte"] = [i // 8 * 8 + 7 - i % 8 for i in range(256)]
    out["reverse-byte-order"] = [248 - i // 8 * 8 + i % 8 for i in range(256)]
    return out


def main() -> None:
    data = inputs()
    s, sq = data["payload"], data["square"]
    alpha = "".join(sorted(set(s)))
    maps = {
        "A1Z26": {c: ord(c) - 64 for c in alpha},
        "A0Z25": {c: ord(c) - 65 for c in alpha},
        "rank0": {c: i for i, c in enumerate(alpha)},
        "rank1": {c: i + 1 for i, c in enumerate(alpha)},
        "square0": {c: sq.index(c) for c in alpha},
        "square1": {c: sq.index(c) + 1 for c in alpha},
        "row0": {c: sq.index(c) // 5 for c in alpha},
        "row1": {c: sq.index(c) // 5 + 1 for c in alpha},
        "col0": {c: sq.index(c) % 5 for c in alpha},
        "col1": {c: sq.index(c) % 5 + 1 for c in alpha},
    }
    predicates = {
        "prime": prime, "prime-basics2357": lambda n: n in (2, 3, 5, 7),
        "odd": lambda n: n % 2 == 1,
    }
    materials: dict[bytes, list[str]] = {}
    masks = []
    for name, mapping in maps.items():
        for pname, predicate in predicates.items():
            ones = "".join(c for c in alpha if predicate(mapping[c]))
            masks.append(dict(map=name, predicate=pname, ones=ones))
            bits = [int(c in ones) for c in s]
            for order_name, order in orders().items():
                ordered = [bits[i] for i in order]
                for complement in (False, True):
                    b = [x ^ complement for x in ordered]
                    raw = B.packed(b)
                    for form, value in (("packed", raw), ("hex", raw.hex().encode()),
                                        ("bit-text", "".join(map(str, b)).encode())):
                        label = f"{name}/{pname}/{order_name}/complement{int(complement)}/{form}"
                        materials.setdefault(value, []).append(label)
    records = []
    blobs = O.primary_blobs()
    for material, labels in materials.items():
        records.append({"labels": labels, "material_hex": material.hex(),
                        "sha256": O.sha(material).hex(), **O.evaluate(material, blobs)})
    exact = [r for r in records if r["direct_hits"] or r["lock_hits"]]
    report = {
        "scope": "Ten numeric maps times prime/2357/odd, both polarities, ten fixed bit orders; packed, hex and ASCII-bit renderings; byte-preserving oracle; both prizes, serializations and open third door",
        "input_sha256": O.sha(data["page"]).hex(), "textarea_sha256": O.sha(data["ta"]).hex(),
        "payload": s, "payload_sha256": O.sha(s.encode()).hex(), "alphabet": alpha,
        "counts": dict(Counter(s)), "maps": maps, "symbol_masks": masks,
        "unique_materials": len(records), "exact_hits": exact,
        "padding_only_events": sum(len(r["padding_only_events"]) for r in records),
        "records": records,
    }
    (HERE / "predicate_report.json").write_text(json.dumps(report, indent=2) + "\n")
    (HERE / "even256.txt").write_text(s + "\n")
    print(json.dumps({k: report[k] for k in ("unique_materials", "exact_hits", "padding_only_events")}, indent=2))


if __name__ == "__main__":
    main()
