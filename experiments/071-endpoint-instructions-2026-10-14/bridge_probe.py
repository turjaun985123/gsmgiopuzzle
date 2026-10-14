"""Audit the 91/472/479 boundary and test fixed cross-stage operations offline."""
from __future__ import annotations

import base64
from itertools import combinations, product
import json
from math import comb
import re
from fractions import Fraction
from pathlib import Path
import sys

from endpoint_probe import HERE, ROOT, O, B, inputs, digest, diagnostics

MARKERS = ("PRIVATEKEY", "MATRIXSUMLIST", "LASTWORDSBEFOREARCHICHOICE",
           "YOURLASTCOMMAND", "THISPASSWORD", "TAKETHEPRIVATEKEY",
           "HASHTHETEXT", "BTCSEED", "YOUWON", "SHAKMODEST")


def apply(c: str, k: str, operation: str) -> bytes:
    assert len(c) == len(k)
    cv, kv = [ord(s) - 65 for s in c], [ord(s) - 65 for s in k]
    if operation == "xor-bytes":
        return bytes(a ^ b for a, b in zip(c.encode(), k.encode()))
    functions = {"C-K": lambda a, b: a - b, "K-C": lambda a, b: b - a,
                 "C+K": lambda a, b: a + b}
    return bytes(65 + functions[operation](a, b) % 26 for a, b in zip(cv, kv))


def markers(raw: bytes) -> list[str]:
    upper = raw.upper()
    return [word for word in MARKERS if word.encode() in upper]


def main() -> None:
    x = inputs()
    full = x["decoded"]
    assert [i for i, c in enumerate(full) if c == "Z"] == [97]
    block, suffix, joined = full[7:98], full[98:], full[:7] + full[98:]
    assert (len(block), len(suffix), len(joined)) == (91, 472, 479)
    architect = (ROOT / "experiments/069-prime-balance-2026-10-13/architect.bin").read_text()
    assert digest(architect.encode()) == "56c43a300e28b86bb43b8dcbae74c43c76bde90b3e1190620fb656f2c94b2241"
    assert architect[472:].startswith("TAKETHEPRIVATEKEY")
    assert architect[479:].startswith("PRIVATEKEY")
    # Re-read the canonical pixels for the prime479 relation. This does not
    # run the historical experiment's main or rewrite its saved outputs.
    sys.path.insert(0, str(ROOT))
    from scripts import extract_grid as G
    from scripts.reproduce_public_claims import spiral_indices
    image = ROOT / "raw/github/puzzlehunt-gsmgio-5btc-puzzle/working/puzzle.png"
    assert digest(image.read_bytes()) == "38125bbdf1ea58b9b30b075bc6bf71e4089d04bba37098317e47097e2f2a1830"
    matrix = G.extract_matrix(G.load_pixels(image))
    colours = "".join(matrix[r][c] for r, c in spiral_indices(14,14) if matrix[r][c] in "BY")
    primes = [n for n in range(2,90) if all(n % d for d in range(2, int(n ** .5) + 1))]
    sums = {c: sum(p for p, colour in zip(primes, colours) if colour == c) for c in "BY"}
    assert len(colours) == len(primes) == 24 and sums == {"B":484, "Y":479}
    assert sums["Y"] == len(joined)
    # Decode the primary VIC digits directly, rather than trusting the saved
    # report's claimed plaintext. This reuses the separately verified table.
    from header_audit import vic_decode
    p32 = (ROOT / "experiments/069-prime-balance-2026-10-13/phase32.bin").read_bytes()
    digits = re.search(rb"\r\n\r\n(\d+)\r\n\r\nRaising the stakes", p32).group(1).decode()
    vic, table = vic_decode(digits)
    assert "".join({v: k for k, v in table.items()}[c] for c in vic) == digits
    lead = x["compact"][:91].upper()
    difference = apply(lead, vic, "C-K").decode()
    assert difference[21:27] == "YOUWON"
    # A known plaintext exercises the exact production operation and marker.
    planted_plain = "YOUWON" + "A" * 85
    planted_cipher = apply(planted_plain, vic, "C+K").decode()
    assert apply(planted_cipher, vic, "C-K") == planted_plain.encode()
    assert markers(apply(planted_cipher, vic, "C-K")) == ["YOUWON"]
    pairs = {
        "block91-vs-lead91": (block, lead),
        "block91-vs-vic91": (block, vic),
        "block91-vs-difference91": (block, difference),
        "suffix472-vs-architect-prefix472": (suffix, architect[:472]),
        "joined479-vs-architect-prefix479": (joined, architect[:479]),
    }
    materials = {}
    for label, (c, k) in pairs.items():
        for direction, ct in (("forward", c), ("reverse", c[::-1])):
            for op in ("C-K", "K-C", "C+K", "xor-bytes"):
                raw = apply(ct, k, op)
                if op == "C-K":
                    assert apply(raw.decode(), k, "C+K") == ct.encode()
                elif op == "K-C":
                    assert apply(raw.decode(), k, "K-C") == ct.encode()
                elif op == "C+K":
                    assert apply(raw.decode(), k, "C-K") == ct.encode()
                else:
                    assert bytes(a ^ b for a, b in zip(raw, k.encode())) == ct.encode()
                forms = (("exact", raw),) if op == "xor-bytes" else (("upper", raw), ("lower", raw.lower()))
                for form, value in forms:
                    materials.setdefault(value, []).append(f"{label}/{direction}/{op}/{form}")
    ta2 = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", x["page"], re.S)[1]
    blobs = {**O.primary_blobs(), "cosmic": base64.b64decode(b"".join(ta2.split()), validate=True)}
    records, structured = [], []
    for raw, labels in materials.items():
        r = dict(labels=labels, material_hex=raw.hex(), sha256=digest(raw),
                 marker_hits=markers(raw), **O.evaluate(raw, blobs))
        passwords = {"direct": raw, "sha256-hex": O.sha(raw).hex().encode(), "sha256-raw": O.sha(raw)}
        for event in r["padding_only_events"]:
            dec = O.decrypt(blobs[event["blob"]], passwords[event["password_form"]], event["kdf"])
            assert dec is not None
            event["diagnostics"] = diagnostics(dec)
            if event["diagnostics"]["structured"]:
                structured.append(dict(labels=labels, event=event))
        records.append(r)
    tail = x["compact"][195:765].upper()
    # In this square only source H has column4, because K is absent from
    # the A..I source. Therefore Z at pairi means tail[i]=tail[285+i]=H.
    column4 = [c for c in "ABCDEFGHI" if x["square"].index(c) % 5 == 4]
    hh = [i for i in range(285) if tail[i] == tail[i + 285] == "H"]
    assert column4 == ["H"] and hh == [48]
    h = tail.count("H")
    unconditional = Fraction(comb(284, h - 2) * 2 ** (h - 2), comb(570, h))
    # Every allowed source assignment for BTCSEED + reversed even SHA KMODEST
    # consumes20 slots and exactly2 H's at separate pairs (positions6 and8).
    # The275 remaining pairs therefore contain h-2 H's; forcing pair48 H/H
    # leaves h-4 H's, one apiece among274 other pairs.
    header_pairs = [tail[i] + tail[i + 285] for i in range(10)]
    assert sum(pair.count("H") for pair in header_pairs) == 2
    allowed = []
    for i, wanted_even in enumerate("TSEDOMKAHS"):
        options = []
        for a, b in product("ABCDEFGHI", repeat=2):
            ar, ac = divmod(x["square"].index(a), 5)
            br, bc = divmod(x["square"].index(b), 5)
            odd, even = x["square"][5 * ar + br], x["square"][5 * ac + bc]
            if even == wanted_even and (i >= 4 or odd == "BCED"[i]):
                options.append(a + b)
        allowed.append(options)
    count_assignments = 0
    for assignment in product(*allowed):
        assert sum(pair.count("H") for pair in assignment) == 2
        assert "HH" not in assignment
        count_assignments += 1
    assert count_assignments == 1024
    conditioned = Fraction(comb(274, h - 4) * 2 ** (h - 4), comb(550, h - 2))
    # Independent exhaustive small cases test the counting formula, including
    # too many H's for a unique double-pair, without relying on simulation.
    toy_cases = 0
    for pair_count in range(2,7):
        for hcount in range(2, 2 * pair_count + 1):
            actual = 0
            for selected in combinations(range(2 * pair_count), hcount):
                used = set(selected)
                doubles = [i for i in range(pair_count) if 2*i in used and 2*i+1 in used]
                actual += doubles == [0]
            expected = comb(pair_count-1, hcount-2)*2**(hcount-2) if hcount-2 <= pair_count-1 else 0
            assert actual == expected
            toy_cases += 1
    census = json.loads((ROOT / "experiments/069-prime-balance-2026-10-13/bifid_audit.json").read_text())
    z_keys = []
    for row in census["key_order_census"]["header_matches"]:
        dec = B.decode(tail, B.square(row["key"]))
        z_keys.append(dict(key=row["key"], Z_indices=[i for i, c in enumerate(dec) if c == "Z"]))
    report = dict(primary_sha256=digest(x["page"]), architect_sha256=digest(architect.encode()),
                  protocol_sha256=digest((HERE / "BRIDGE_PROTOCOL.md").read_bytes()),
                  controls={"VIC_inverse": "PASS", "YOUWON_primary": "PASS",
                            "planted_decode_and_marker": "PASS", "all_operation_inverses": "PASS",
                            "header_assignments_proved": count_assignments, "null_formula_exhaustive_toy_cases": toy_cases,
                            "canonical_pixels_and_prime_sums": "PASS"},
                  canonical_prime_relation={"image_sha256":digest(image.read_bytes()), "colours":colours,
                                            "first24_primes":primes, "sums":sums, "joined_matches_Y":True},
                  boundaries={"seed": full[:7], "seed_length": 7, "Z_index": 97,
                              "block_through_Z": block, "block_length": len(block),
                              "suffix_length": len(suffix), "rejoined_length": len(joined),
                              "architect_472": architect[472:511], "architect_479": architect[479:511]},
                  source_Z={"column4_source_symbols": column4, "H_count": h,
                            "unique_HH_pair_index": hh[0], "source_positions": [48,333],
                            "header_source_pairs": header_pairs,
                            "fixed_pair_null_fraction": str(unconditional),
                            "fixed_pair_null_probability": float(unconditional),
                            "conditioned_on_header_fraction": str(conditioned),
                            "conditioned_on_header_probability": float(conditioned),
                            "caveat": "Post-hoc fixed-method diagnostic. Do not multiply by header probability as a global significance claim. Source H/H and Z are identical evidence; four BTCSEED keys share the boundary."},
                  header_key_Z_census=z_keys, unique_materials=len(records),
                  labeled_materials=sum(len(r["labels"]) for r in records),
                  exact_hits=[r for r in records if r["direct_hits"] or r["lock_hits"]],
                  primary_marker_hits=[r for r in records if r["marker_hits"]],
                  structured_plaintexts=structured,
                  padding_only_events=sum(len(r["padding_only_events"]) for r in records), records=records)
    (HERE / "bridge_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("boundaries", "source_Z", "unique_materials",
                     "labeled_materials", "exact_hits", "primary_marker_hits", "structured_plaintexts",
                     "padding_only_events")}, indent=2))


if __name__ == "__main__":
    main()
