"""Bounded bit readings that depend on both Bifid channels.

This differs from the exhaustive static even-letter partition search: the same
even letter may give different bits according to its aligned odd symbol.
The first four primes and arithmetic rules are hypotheses, not decoded orders.
"""
from __future__ import annotations
import itertools
import json

from probe import B, HERE, O, inputs, prime


def main() -> None:
    d = inputs()
    s, selector, sq = d["payload"], d["selector"], d["square"]
    alpha = "".join(sorted(set(s)))
    maps = {
        "A0Z25": [ord(c) - 65 for c in s],
        "A1Z26": [ord(c) - 64 for c in s],
        "rank0": [alpha.index(c) for c in s],
        "rank1": [alpha.index(c) + 1 for c in s],
        "square0": [sq.index(c) for c in s],
        "square1": [sq.index(c) + 1 for c in s],
    }
    predicates = {
        "prime-sum": lambda x, p: prime(x + p),
        "prime-absolute-difference": lambda x, p: prime(abs(x - p)),
        "divisible": lambda x, p: x % p == 0,
        "prime-residue": lambda x, p: prime(x % p),
        "quotient-odd": lambda x, p: (x // p) % 2,
        "residue-odd": lambda x, p: (x % p) % 2,
        "below-prime": lambda x, p: x < p,
        "sum-odd": lambda x, p: (x + p) % 2,
    }
    materials = {}
    for primes in itertools.permutations((2, 3, 5, 7)):
        mapping = dict(zip("BCDE", primes))
        ps = [mapping[c] for c in selector]
        for mapname, values in maps.items():
            for pname, predicate in predicates.items():
                bits = [int(predicate(x, p)) for x, p in zip(values, ps)]
                for reverse in (False, True):
                    b = bits[::-1] if reverse else bits
                    for complement in (False, True):
                        use = [v ^ complement for v in b]
                        raw = B.packed(use)
                        label = f"{''.join(map(str,primes))}/{mapname}/{pname}/reverse{int(reverse)}/complement{int(complement)}"
                        for form, value in (("packed", raw), ("hex", raw.hex().encode()),
                                            ("bit-text", "".join(map(str, use)).encode())):
                            materials.setdefault(value, []).append(label + "/" + form)
    # The square itself defines the two odd-channel coordinate bits, requiring
    # no prime assignment. XOR with an even-letter predicate is a simple mask.
    selectors = {
        "odd-row": [sq.index(c) // 5 for c in selector],
        "odd-col": [sq.index(c) % 5 for c in selector],
        "odd-coordinate-xor": [(sq.index(c) // 5) ^ (sq.index(c) % 5) for c in selector],
    }
    for selectorname, mask in selectors.items():
        for mapname, values in maps.items():
            for pname, predicate in (("prime", prime), ("2357", lambda x: x in (2, 3, 5, 7)),
                                      ("odd", lambda x: x % 2)):
                bits = [int(predicate(x)) ^ m for x, m in zip(values, mask)]
                for reverse in (False, True):
                    b = bits[::-1] if reverse else bits
                    for complement in (False, True):
                        raw = B.packed([v ^ complement for v in b])
                        label = f"coordinate-mask/{selectorname}/{mapname}/{pname}/reverse{int(reverse)}/complement{int(complement)}"
                        materials.setdefault(raw, []).append(label)
    blobs = O.primary_blobs()
    records = []
    for raw, labels in materials.items():
        records.append({"labels": labels, "material_hex": raw.hex(), "sha256": O.sha(raw).hex(),
                        **O.evaluate(raw, blobs)})
    report = {
        "scope": "24 assignments of 2,3,5,7 to aligned B/C/D/E, six fixed even numeric maps, eight predicates, both polarities/directions and three renderings; plus three square-coordinate XOR masks. Checks both prize addresses/serializations, open door, small and p32.",
        "payload_sha256": O.sha(s.encode()).hex(), "selector_sha256": O.sha(selector.encode()).hex(),
        "unique_materials": len(records), "exact_hits": [r for r in records if r["direct_hits"] or r["lock_hits"]],
        "padding_only_events": sum(len(r["padding_only_events"]) for r in records), "records": records,
    }
    (HERE / "coupled_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("unique_materials", "exact_hits", "padding_only_events")}, indent=2))


if __name__ == "__main__":
    main()
