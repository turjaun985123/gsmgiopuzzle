"""Independently reproduce and test the YOUWON / reversed MODEST link.

The community terminal reading was only a secondary assertion in snapshot 069.
No imported foreign code is run. Conditional probabilities count overlapping
header constraints jointly and do not claim global significance.
"""
from __future__ import annotations

import base64
from collections import Counter
from fractions import Fraction
import itertools
import json
import random
import re

from probe import B, HERE, O, PREVIOUS, inputs


def vic_decode(digits: str) -> tuple[str, dict[str, str]]:
    alphabet = "FUBCDORA/LETHINGKYMVPS.JQZXW"
    assert len(alphabet) == len(set(alphabet)) == 28
    top = "02356789"  # The two prefix columns 1 and 4 are blank.
    table = dict(zip(top, alphabet[:8]))
    table.update({str(prefix) + str(c): alphabet[8 + row * 10 + c]
                  for row, prefix in enumerate((1, 4)) for c in range(10)})
    out, i = [], 0
    while i < len(digits):
        width = 2 if digits[i] in "14" else 1
        out.append(table[digits[i:i + width]])
        i += width
    return "".join(out), table


def longest_runs(bits: str) -> list[list[int]]:
    return sorted([[m.start(), len(m.group())] for m in re.finditer("1+", bits)],
                  key=lambda v: (-v[1], v[0]))


def joint_header_null(tail: str, square: str) -> dict:
    # Output odd/even pair i comes from the row/column coordinates of input
    # positions i and i+285. BTCSEED fixes odd B,C,E,D and even T,S,E. The
    # reversed seven-letter rail KMODEST fixes even T,S,E,D,O,M,K, including
    # the overlap, which must not be counted as independent evidence.
    allowed = []
    for i in range(7):
        pairs = []
        for a, b in itertools.product("ABCDEFGHI", repeat=2):
            ar, ac = divmod(square.index(a), 5)
            br, bc = divmod(square.index(b), 5)
            odd, even = square[5 * ar + br], square[5 * ac + bc]
            if even != "TSEDOMK"[i]:
                continue
            if i < 4 and odd != "BCED"[i]:
                continue
            pairs.append(a + b)
        allowed.append(pairs)
    bag = Counter(tail)
    probability = Fraction(0)
    alternatives = 0
    for pairs in itertools.product(*allowed):
        required = "".join(pairs)
        remaining = bag.copy()
        p = Fraction(1)
        for i, c in enumerate(required):
            p *= Fraction(remaining[c], len(tail) - i)
            remaining[c] -= 1
        probability += p
        alternatives += 1
    return dict(exact_fraction=str(probability), probability=float(probability),
                allowed_source_assignments=alternatives,
                allowed_pair_counts=list(map(len, allowed)),
                model="Fixed primary TAIL letter bag, fixed LEAD square, period and both named prefix readings; all 14 source slots sampled without replacement",
                caveat="Diagnostic only: MODEST, direction and window were reported after exploration. Three even letters overlap BTCSEED; the calculation counts them once.")


def main() -> None:
    data = inputs()
    phase32 = (PREVIOUS / "phase32.bin").read_bytes()
    digits = re.search(rb"\r\n\r\n(\d+)\r\n\r\nRaising the stakes", phase32).group(1).decode()
    vic, table = vic_decode(digits)
    assert len(vic) == 91
    assert "".join({v: k for k, v in table.items()}[c] for c in vic) == digits
    lead = data["compact"][:91].upper()
    difference = "".join(chr(65 + (ord(a) - ord(b)) % 26) for a, b in zip(lead, vic))
    assert difference[21:27] == "YOUWON"
    borrow = "".join(str(int(a < b)) for a, b in zip(lead, vic))
    rail = "".join(str(int(c not in "FUBCDORA")) for c in vic)
    checkpoints = {
        "s91": (lead.lower(), "71fe46259e270c113529dfaded4b59c59a9dffd826a7202ab07fc498b6a2c5ca"),
        "m91": (vic.lower(), "2fbfbef7442558f17ecc866a0b89ed491c41abc042df4d41452835adff09e9d3"),
        "difference": (difference, "f17857308a886531637b33c9ddb92952206c286519412278ba9f836ffc69336e"),
        "borrow_rail": (borrow, "ccf4c906024ce25a4cad66f2a78deecc216a39a791d5c1402f30374ee749ac0e"),
        "vic_rail": (rail, "2d3b44885d39ccc2471ef0e67bab18ce8f087d816ea4cbb07cf21be77d5baee3"),
    }
    check_results = {k: O.sha(s.encode()).hex() == expected for k, (s, expected) in checkpoints.items()}
    assert all(check_results.values())
    # Census already completed in 069: only eight keys out of 9! meet BTCSEED.
    # Reusing that complete list avoids repeating the expensive census.
    header_keys = json.loads((PREVIOUS / "bifid_audit.json").read_text())["key_order_census"]["header_matches"]
    key_records = []
    tail = data["compact"][195:765].upper()
    for record in header_keys:
        sq = B.square(record["key"])
        decoded = B.decode(tail, sq)
        rail7 = decoded[1:14:2][::-1]
        rail10 = decoded[1:20:2][::-1]
        key_records.append(dict(key=record["key"], first14=decoded[:14],
                                reversed_even7=rail7, has_KMODEST=rail7 == "KMODEST",
                                reversed_even10=rail10, has_SHAKMODEST=rail10 == "SHAKMODEST",
                                even256=record["after_IO_deletion"] == 256))
    assert sum(r["has_KMODEST"] for r in key_records) == 2
    assert [r["key"] for r in key_records if r["has_KMODEST"] and r["even256"]] == [data["key"]]
    assert [r["key"] for r in key_records if r["has_SHAKMODEST"]] == [data["key"]]
    assert data["decoded"][1:14:2] == "TSEDOMK"
    assert data["decoded"][1:20:2][::-1] == "SHAKMODEST"
    coords = tuple(v + 1 for v in divmod(data["square"].index("K"), 5))
    be = "".join(chr(64 + v) for v in coords)
    assert coords == (2, 5) and be == "BE"

    # Primary instruction syntax: only the already established a..i digit
    # substitution at the identifier positions, not every letter of the text.
    assert data["compact"][860:866] == data["compact"][1063:1069] == "shabef"
    sha_identifier = "sha" + "".join(str(ord(c) - 96) for c in "bef")
    assert sha_identifier == "sha256"

    # New onward scope: the reported terminal strings through the corrected
    # dual-target, byte-preserving verifier and *all three primary envelopes*.
    # Older public terminal-string gates tested scalars only.
    page = data["page"]
    ta2 = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[1]
    blobs = {**O.primary_blobs(), "cosmic": base64.b64decode(b"".join(ta2.split()), validate=True)}
    materials = {}
    for name, text in {
        "YOUWON": "YOUWON", "KMODEST": "KMODEST", "MODEST": "MODEST", "BEMODEST": "BEMODEST",
        "terminal": "YOUWONBEMODEST", "terminal-spaced": "YOU WON BE MODEST",
        "seed-terminal": "BTCSEEDYOUWONBEMODEST",
        "rail7": "TSEDOMK", "primary-first14": data["decoded"][:14],
    }.items():
        for case, value in (("upper", text), ("lower", text.lower())):
            materials[name + "/" + case] = value.encode()
    records = [{"label": name, "material_hex": raw.hex(), **O.evaluate(raw, blobs)}
               for name, raw in materials.items()]

    # A finite shuffle diagnostic for the fixed YOUWON string, no target search
    # and no keyword hunt. The borrow run is not independent corroboration.
    rng = random.Random(20261013)
    chars = list(vic)
    trials, any_youwon = 100000, 0
    for _ in range(trials):
        rng.shuffle(chars)
        d = "".join(chr(65 + (ord(a) - ord(b)) % 26) for a, b in zip(lead, chars))
        any_youwon += "YOUWON" in d
    report = {
        "status": "PROMISING_HEADER_LINK_REPRODUCED; NO_PRIZE_KEY",
        "primary_sha256": O.sha(data["page"]).hex(), "phase32_sha256": O.sha(phase32).hex(),
        "vic_digits": digits, "vic_table": table, "vic_plaintext": vic,
        "lead91": lead, "difference": difference, "YOUWON_index": 21,
        "middle49": difference[21:70], "suffix_after_YOUWON64": difference[27:],
        "borrow_rail": borrow, "vic_rail": rail, "borrow_runs": longest_runs(borrow),
        "vic_runs": longest_runs(rail), "published_checkpoints_pass": check_results,
        "bifid_prefix14": data["decoded"][:14], "even7": "TSEDOMK", "reversed_even7": "KMODEST",
        "even10": "TSEDOMKAHS", "reversed_even10": "SHAKMODEST",
        "BTCSEED_and_SHAKMODEST_keys": 1,
        "SHAKMODEST_literal_note": "This exact ten-letter suffix of the fully reversed even285 rail extends the community's KMODEST reading. It is also the reversed first ten even letters; no I/O deletion is used.",
        "K_coordinates_one_based": coords, "coordinate_letters": be,
        "interpretation": "Expanding only K to BE makes BE MODEST. This selected expansion is not a forced algorithm for the remaining ciphertext.",
        "header_key_records": key_records,
        "full_key_census_from_069": 362880, "BTCSEED_and_KMODEST_keys": 2,
        "BTCSEED_KMODEST_and_even256_keys": 1,
        "joint_header_fixed_bag_null": joint_header_null(tail, data["square"]),
        "YOUWON_shuffle_diagnostic": dict(trials=trials, seed=20261013, any_youwon=any_youwon,
            scope="Fixed lead; uniform permutations of VIC letters; search for fixed YOUWON at any position. Zero events would give only finite resolution, never probability zero. No adjustment for historical transforms or other words."),
        "instruction_identifier": sha_identifier,
        "instructions_read_as": ["sha256 ourfirsthintisyourlastcommand", "sha256 ans too"],
        "terminal_probe": dict(unique_materials=len(records), blobs={k: O.sha(v).hex() for k, v in blobs.items()},
                               exact_hits=[r for r in records if r["direct_hits"] or r["lock_hits"]],
                               padding_events=sum(len(r["padding_only_events"]) for r in records), records=records),
    }
    (HERE / "header_audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("status", "bifid_prefix14", "even7", "reversed_even7", "K_coordinates_one_based", "BTCSEED_KMODEST_and_even256_keys", "joint_header_fixed_bag_null", "YOUWON_shuffle_diagnostic")}, indent=2))


if __name__ == "__main__":
    main()
