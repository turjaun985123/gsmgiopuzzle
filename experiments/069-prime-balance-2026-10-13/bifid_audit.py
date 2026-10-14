"""Separate real Bifid evidence from consequences of the chosen square.

All puzzle data comes directly from the preserved creator HTML. No captured
foreign code is executed. The exact key-permutation census is diagnostic,
not a password search. A small, explicit binary interpretation is then gated.
"""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
import hashlib
import hmac
import itertools
import json
import math
from pathlib import Path
import re
import sys

import base58

import offline_oracle as O

HERE = Path(__file__).resolve().parent
ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"


def square(key: str) -> str:
    return key + "".join(c for c in ALPHABET if c not in key)


def decode(text: str, sq: str) -> str:
    # Independent expression of the whole-period coordinate split: put the
    # source's successive row/column coordinates in one vector and bisect it.
    coordinates = [v for c in text for v in divmod(sq.index(c), 5)]
    n = len(text)
    return "".join(sq[5 * r + c] for r, c in zip(coordinates[:n], coordinates[n:]))


def encode(text: str, sq: str) -> str:
    rows, cols = zip(*(divmod(sq.index(c), 5) for c in text))
    coordinates = rows + cols
    return "".join(sq[5 * coordinates[i] + coordinates[i + 1]]
                   for i in range(0, len(coordinates), 2))


def packed(bits: list[int]) -> bytes:
    assert len(bits) % 8 == 0 and set(bits) <= {0, 1}
    return bytes(sum(b << (7 - j) for j, b in enumerate(bits[i:i + 8]))
                 for i in range(0, len(bits), 8))


def main() -> None:
    page = (O.ROOT / "raw/web/live/salphaseion/response.bin").read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    assert key == "DBIFHCEGA" and len(tail) == 570
    sq = square(key)
    output = decode(tail, sq)
    assert encode(output, sq) == tail
    sys.path.insert(0, str(O.ROOT / "experiments/sal_final_search"))
    import sal_bifid as historical
    assert historical.bifid_decode(tail, list(sq), 570) == output
    assert output.startswith("BTCSEED")
    yin, yang = output[::2], output[1::2]
    keep = [i for i, c in enumerate(yang) if c not in "IO"]
    assert len(keep) == 256
    assert O.sha("".join(yang[i] for i in keep).encode()).hex() == (
        "1740b55ba5d224e86f61054bacd7caf90a8cf2c4418535c67d092903c4509f35")

    # Algebraic proof, not a random simulation: input A..I lies in square
    # rows 0/1, so every odd output comes from the upper-left 2x2 block.
    forced = {sq[5 * (sq.index(a) // 5) + sq.index(b) // 5]
              for a in "ABCDEFGHI" for b in "ABCDEFGHI"}
    assert forced == set("BCDE")
    for i in range(285):
        a, b = divmod(sq.index(tail[i]), 5), divmod(sq.index(tail[285 + i]), 5)
        assert yin[i] == sq[5 * a[0] + b[0]]
        assert yang[i] == sq[5 * a[1] + b[1]]

    # Exhaust the fixed 9! key orders while keeping the same alphabet
    # completion, direction and period. No key was sent to an external site.
    header_keys = []
    fixed = "".join(c for c in ALPHABET if c not in "ABCDEFGHI")
    for perm in itertools.permutations("ABCDEFGHI"):
        trial_sq = "".join(perm) + fixed
        pos = {c: divmod(i, 5) for i, c in enumerate(perm)}
        prefix = ""
        for i in range(4):
            a, b = pos[tail[i]], pos[tail[285 + i]]
            prefix += trial_sq[5 * a[0] + b[0]] + trial_sq[5 * a[1] + b[1]]
            if not "BTCSEED".startswith(prefix[:7]):
                break
        if prefix.startswith("BTCSEED"):
            whole = decode(tail, trial_sq)
            even = whole[1::2]
            header_keys.append({"key": "".join(perm), "header": prefix,
                                "I": even.count("I"), "O": even.count("O"),
                                "after_IO_deletion": len(even.replace("I", "").replace("O", "")),
                                "is_lead_first_occurrence_key": "".join(perm) == key})
    assert len(header_keys) == 8
    assert sum(r["after_IO_deletion"] == 256 for r in header_keys) == 2

    # Exact fixed-bag shuffle null for this key and this seven-letter header.
    # It fixes source slots 0=F,1=A,2=E,285=A,286=I,287=E and requires
    # slots 3 and 288 to be in square row 0. This is eight source positions.
    bag = Counter(tail)
    exact_probability = Fraction(1)
    remaining = dict(bag)
    for i, c in enumerate("FAEAIE"):
        exact_probability *= Fraction(remaining[c], 570 - i)
        remaining[c] -= 1
    row0_remaining = sum(remaining[c] for c in sq[:5])
    exact_probability *= Fraction(row0_remaining * (row0_remaining - 1), 564 * 563)
    assert exact_probability == Fraction(844565865, 1914387165111736)

    # The 256 kept pairs carry two *canonical* row bits per pair. Unlike
    # an arbitrary B/C/D/E rank, these are supplied by the verified square.
    rows_a = [sq.index(tail[i]) // 5 for i in keep]
    rows_b = [sq.index(tail[285 + i]) // 5 for i in keep]
    assert set(rows_a + rows_b) == {0, 1}
    pair64 = packed([bit for a, b in zip(rows_a, rows_b) for bit in (a, b)])
    a32, b32 = packed(rows_a), packed(rows_b)
    seeds = {
        "coordinate-A": a32, "coordinate-B": b32,
        "interleaved-first-half": pair64[:32], "interleaved-last-half": pair64[32:],
        "coordinate-xor": bytes(a ^ b for a, b in zip(a32, b32)),
        "interleaved-full": pair64,
        "coordinate-A-then-B": a32 + b32, "coordinate-B-then-A": b32 + a32,
    }
    seeds.update({name + "/complement": bytes(b ^ 255 for b in data)
                  for name, data in list(seeds.items())})

    # Known-answer witness from the BIP32 specification, test vector 1.
    xprv = base58.b58decode_check(
        "xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi")
    vector = hmac.new(b"Bitcoin seed", bytes(range(16)), hashlib.sha512).digest()
    assert vector[:32] == xprv[-32:] and vector[32:] == xprv[13:45]
    materials = dict(seeds)
    materials.update({name + "/BIP32-master": hmac.new(b"Bitcoin seed", seed, hashlib.sha512).digest()[:32]
                      for name, seed in seeds.items()})
    records = []
    for name, data in materials.items():
        records.append({"label": name, "material_hex": data.hex(),
                        "sha256": O.sha(data).hex(), **O.evaluate(data, O.primary_blobs())})
    hits = [r for r in records if r["direct_hits"] or r["lock_hits"]]
    result = {
        "status": "STRUCTURAL_HEADER_CONFIRMED; BOUNDED_KEY_TEST_" + ("HIT" if hits else "NEGATIVE"),
        "primary_input_sha256": O.sha(page).hex(), "textarea_sha256": O.sha(ta).hex(),
        "lead_key": key, "square_rows": [sq[i:i + 5] for i in range(0, 25, 5)],
        "output_sha256": O.sha(output.encode()).hex(), "output_header": output[:40],
        "inverse_roundtrip_and_independent_implementation": True,
        "forced_quad": {"symbols": sorted(forced), "status": "ALGEBRAICALLY_FORCED_FOR_ANY_A_TO_I_INPUT",
                        "explanation": "odd=combine source row coordinates; even=combine source column coordinates"},
        "key_order_census": {"tested": math.factorial(9), "header_matches": header_keys,
                             "conditional_fraction": len(header_keys) / math.factorial(9)},
        "header_fixed_bag_null": {"exact_fraction": str(exact_probability), "probability": float(exact_probability),
                                  "scope": "Fixed key, period, start, target header and TAIL letter counts; not adjusted for historical cipher/key/period/header search."},
        "binary_seed_probe": {"motivation": "256 aligned kept pairs -> two 256-bit coordinate streams, or one 512-bit interleave; BTCSEED motivates BIP32 master-only test",
                              "material_count": len(materials), "records": records, "exact_hits": hits,
                              "BIP32_control": "official test vector 1 master private key and chain code passed",
                              "BIP32_source": "https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki#master-key-generation",
                              "scope": "Explicit direct/raw/hash/reversal/complement and BIP32-master readings only; no child-path search."},
    }
    (HERE / "bifid_audit.json").write_text(json.dumps(result, indent=2) + "\n")
    (HERE / "bifid_output.txt").write_text(output + "\n")
    print(json.dumps({"status": result["status"], "key_orders": math.factorial(9),
                      "BTCSEED_matches": len(header_keys), "fixed_bag_probability": float(exact_probability),
                      "key_materials": len(materials), "exact_hits": len(hits)}, indent=2))


if __name__ == "__main__":
    main()
