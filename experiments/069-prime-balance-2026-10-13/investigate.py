"""Independently audit the 479 lead, then repair a bounded oracle coverage gap.

Run from any directory. Reads canonical puzzle pixels and preserved primary
page bytes. Foreign source captures are provenance only and are never executed.
"""
from __future__ import annotations

import base64
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import platform
import re
import sys

import numpy as np

import offline_oracle as O

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import extract_grid as G
from scripts.reproduce_public_claims import spiral_indices

IMAGE = ROOT / "raw/github/puzzlehunt-gsmgio-5btc-puzzle/working/puzzle.png"
PHASE_PAGE = ROOT / "raw/web/live/phase2/response.bin"
SAL_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"


def hash_file(path: Path) -> dict:
    data = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def beaufort(ciphertext: str, offset: int = 0) -> str:
    key = "thematrixhasyou"
    return "".join(chr(65 + (ord(key[(i + offset) % len(key)]) - ord(c)) % 26)
                   for i, c in enumerate(ciphertext))


def authenticated_stages() -> dict:
    textareas = re.findall(r"<textarea[^>]*>(.*?)</textarea>", PHASE_PAGE.read_text(), re.S)
    phase2 = O.decrypt(base64.b64decode(textareas[0]),
                       O.sha(b"causality").hex().encode(), "sha256")
    assert phase2 is not None and b"keymakers" in phase2
    # Previously solved answers, retained verbatim including case and spaces.
    seven_parts = [
        "causality", "Safenet", "Luna", "HSM", "11110",
        "0x736B6E616220726F662074756F6C69616220646E6F63657320666F206B6E697262206E6F20726F6C6C65636E61684320393030322F6E614A2F33302073656D695420656854",
        "B5KR/1r5B/2R5/2b1p1p1/2P1k1P1/1p2P2p/1P2P2P/3N1N2 b - - 0 1",
    ]
    answer3 = "".join(seven_parts).encode()
    assert len(answer3) == 227
    password3 = O.sha(answer3).hex().encode()
    assert password3 == b"1a57c572caf3cf722e41f5f9cf99ffacff06728a43032dd44c481c77d2ec30d5"
    phase3 = O.decrypt(base64.b64decode(textareas[1]), password3, "sha256")
    assert phase3 is not None and len(phase3) == 4090
    nested = re.search(rb"U2FsdGVk[A-Za-z0-9+/=\r\n]+", phase3).group()
    answer32 = b"jacquefrescogiveitjustonesecondheisenbergsuncertaintyprinciple"
    password32 = O.sha(answer32).hex().encode()
    assert password32 == b"250f37726d6862939f723edc4f993fde9d33c6004aab4f2203d9ee489d61ce4c"
    phase32 = O.decrypt(base64.b64decode(nested), password32, "sha256")
    assert phase32 is not None and len(phase32) == 2422
    marker = b"One for one, four for one.\r\n\r\n"
    start = phase32.index(marker) + len(marker)
    end = phase32.index(b"\r\n\r\n151659", start)
    symbols = phase32[start:end]
    # The puzzle uses ENCODING Latin-1 glyphs into EBCDIC, not decoding bytes
    # as EBCDIC. CP273 and CP1141 differ only at the euro/currency character,
    # absent here: there is no 0xa4 in this record.
    assert b"\xa4" not in symbols
    ciphertext = symbols.decode("latin1").encode("cp273").decode("ascii")
    assert set(ciphertext) == set("abcdefghijklmnopqrstuvwxyz")
    architect = beaufort(ciphertext)
    assert O.sha(architect.encode()).hex() == "56c43a300e28b86bb43b8dcbae74c43c76bde90b3e1190620fb656f2c94b2241"
    assert architect[479:].startswith("PRIVATEKEYYOUVEEARNEDITBUTPLEASE")
    assert beaufort(ciphertext[479:], offset=479) == architect[479:]
    blobs = O.primary_blobs()
    # The p32 lock must also be an actual substring of authenticated bytes.
    assert blobs["p32"] == base64.b64decode(re.search(rb"U2FsdGVk[A-Za-z0-9+/=\r\n]+", phase32).group())
    for name, value in (("phase2", phase2), ("phase3", phase3),
                        ("phase32", phase32), ("architect", architect.encode())):
        (HERE / (name + ".bin")).write_bytes(value)
    return {"phase2": phase2, "phase3": phase3, "phase32": phase32,
            "symbols": symbols, "ciphertext": ciphertext, "architect": architect,
            "blobs": blobs}


def canonical_grid() -> tuple[list[list[str]], list[tuple[int, int]]]:
    px = G.load_pixels(IMAGE)
    matrix = G.extract_matrix(px)
    # Independent classifier uses vectorized exact fill counts, rather than
    # the production classifier's Python Counter or a center sample.
    alternative = []
    for r in range(14):
        row = []
        for c in range(14):
            cell = px[r * 75:(r + 1) * 75,
                      round(c * px.shape[1] / 14):round((c + 1) * px.shape[1] / 14)]
            counts = {colour: int(np.all(cell == rgb, axis=2).sum())
                      for rgb, colour in G.CANONICAL.items()}
            row.append(max(counts, key=counts.get))
        alternative.append(row)
    assert alternative == matrix
    order = spiral_indices(14, 14)
    cells = [matrix[r][c] for r, c in order]
    assert G.spiral_read(matrix) == cells
    assert G.decode(cells) == (G.EXPECTED_URL, "0000", G.EXPECTED_FRAME)
    assert Counter(cells) == Counter(G.EXPECTED_COUNTS)
    return matrix, order


def prime_audit(matrix: list[list[str]], order: list[tuple[int, int]], architect: str) -> dict:
    primes = [n for n in range(2, 90) if all(n % d for d in range(2, math.isqrt(n) + 1))]
    markers = [(i, r, c, matrix[r][c]) for i, (r, c) in enumerate(order)
               if matrix[r][c] in "BY"]
    colours = "".join(m[3] for m in markers)
    blue = [p for p, m in zip(primes, markers) if m[3] == "B"]
    yellow = [p for p, m in zip(primes, markers) if m[3] == "Y"]
    assert (len(primes), sum(blue), sum(yellow)) == (24, 484, 479)
    difference = sum(blue) - sum(yellow)
    zero_options = []
    small_blue = [p for p in blue if p <= difference]
    for size in range(1, len(small_blue) + 1):
        zero_options.extend(list(v) for v in itertools.combinations(small_blue, size)
                            if sum(v) == difference)
    assert zero_options == [[5], [2, 3]]
    null_dist = Counter()
    joint = single_balance = 0
    for indices in itertools.combinations(range(24), 9):
        total = sum(primes[i] for i in indices)
        null_dist[total] += 1
        delta = sum(primes) - 2 * total
        if delta in primes and primes.index(delta) not in indices:
            single_balance += 1
        if total == 479 and primes.index(5) not in indices:
            joint += 1
    count = math.comb(24, 9)
    assert (count, null_dist[479], joint, single_balance) == (1307504, 3040, 2523, 33701)
    # Sensitivity to explicit order changes; this is not an exhaustive account
    # of every convention tried in historical research.
    readings = {
        "solved-spiral": order, "reversed-spiral": order[::-1],
        "row-major": list(itertools.product(range(14), repeat=2)),
        "column-major": [(r, c) for c in range(14) for r in range(14)],
    }
    sensitivity = {}
    for name, positions in readings.items():
        sequence = [matrix[r][c] for r, c in positions if matrix[r][c] in "BY"]
        b = sum(p for p, colour in zip(primes, sequence) if colour == "B")
        y = sum(p for p, colour in zip(primes, sequence) if colour == "Y")
        sensitivity[name] = {"blue": b, "yellow": y, "difference": b - y,
                             "yellow_lands_privatekey": architect[y:].startswith("PRIVATEKEY")}
    return {
        "status": "CONFIRMED_ARITHMETIC_AND_BOUNDARY; PROMISING_FITTED_INTERPRETATION",
        "colours": colours, "first_24_primes": primes, "blue": blue, "yellow": yellow,
        "blue_sum": sum(blue), "yellow_sum": sum(yellow), "difference": difference,
        "zero_subsets": zero_options, "single_prime_choice_unique": True,
        "unrestricted_zero_subset_unique": False,
        "boundary_zero_based": 479, "boundary_one_based": 480,
        "boundary_text": architect[479:619],
        "markers": [{"spiral_index_zero_based": i, "row_zero_based": r,
                     "column_zero_based": c, "colour": colour, "prime": p,
                     "url_character": G.EXPECTED_URL[(i - 7) // 8]}
                    for p, (i, r, c, colour) in zip(primes, markers)],
        "fixed_count_null": {
            "model": "All choices of 9 yellow positions among 24; no order or convention search",
            "total": count, "exact_yellow_479": null_dist[479],
            "p_exact_yellow_479": null_dist[479] / count,
            "exact_479_and_blue5": joint, "p_exact_479_and_blue5": joint / count,
            "any_single_blue_prime_balance": single_balance,
            "p_any_single_blue_prime_balance": single_balance / count,
            "limitation": "Conditional descriptive probabilities, not a globally adjusted significance test; the lead was discovered after other searches.",
        },
        "order_sensitivity": sensitivity,
    }


def bounded_followup(stages: dict) -> dict:
    text, symbols, ct = stages["architect"], stages["symbols"], stages["ciphertext"]
    materials = {}
    for label, value in {
        "balanced-value": "479", "balanced-pair": "479479", "unbalanced-pair": "484479",
        "privatekey-label": "PRIVATEKEY", "first32-after479": text[479:511],
        "first140-after479": text[479:619], "suffix479": text[479:],
        "suffix-after-privatekey": text[489:], "prefix479": text[:479],
        "prefix484": text[:484], "lastwords-immediately-before479": text[472:479],
        "cut479-beaufort-reset": beaufort(ct[479:]),
    }.items():
        materials[label + "/exact"] = value.encode()
        materials[label + "/lower"] = value.lower().encode()
    for offset in (479, 484):
        materials[f"raw-symbol-suffix/{offset}"] = symbols[offset:]
        materials[f"raw-symbol-first32/{offset}"] = symbols[offset:offset + 32]
        materials[f"transliterated-suffix/{offset}"] = ct[offset:].encode()
    materials["zero-blue5/url-with-third-char-zero"] = b"gs\0g.io/theseedisplanted"
    materials["zero-blue2-3/url-with-first-two-zero"] = b"\0\0mg.io/theseedisplanted"
    results, seen = [], set()
    for label, value in materials.items():
        if value in seen:
            continue
        seen.add(value)
        result = O.evaluate(value, stages["blobs"])
        results.append({"label": label, "material_hex": value.hex(),
                        "sha256": O.sha(value).hex(), **result})
    return {"scope": "Small literal 479 boundary and raw-symbol readings, plus both exact zero-subset alternatives; no claim of novel global coverage",
            "unique_materials": len(results), "records": results,
            "exact_hits": [r for r in results if r["direct_hits"] or r["lock_hits"]],
            "padding_events": sum(len(r["padding_only_events"]) for r in results)}


def sal_literals() -> dict:
    html = SAL_PAGE.read_text()
    ta = re.findall(r"<textarea[^>]*>(.*?)</textarea>", html, re.S)[0]
    compact = "".join(ta.split())
    def binary(s: str) -> str:
        bits = "".join(str("ab".index(c)) for c in s)
        return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)).decode()
    def decimal_hex(s: str) -> str:
        digits = "".join("0" if c == "o" else str(ord(c) - 96) for c in s)
        value = int(digits)
        return value.to_bytes((value.bit_length() + 7) // 8, "big").decode()
    decoded = {"MID104": binary(compact[91:195]),
               "R1_63": decimal_hex(compact[766:829]),
               "R2_29": decimal_hex(compact[830:859]),
               "R4A40": binary(compact[959:999])}
    assert decoded == {"MID104": "matrixsumlist", "R1_63": "lastwordsbeforearchichoice",
                       "R2_29": "thispassword", "R4A40": "enter"}
    instructions = {"R3ENG35": compact[860:895], "R4C12": compact[1063:1075]}
    assert instructions == {"R3ENG35": "shabefourfirsthintisyourlastcommand", "R4C12": "shabefanstoo"}
    return {"status": "CONFIRMED_FROM_PRIMARY_BYTES", "decoded_fields": decoded,
            "visible_instructions": instructions,
            "secondanswer_literal_present": "secondanswer" in compact or "secondanswer" in "".join(decoded.values()),
            "boundary": "Four independently decoded fields and two instruction strings are confirmed. The public seven-password resolution is an interpretation, not seven independent literal decodes."}


def replay_saved_candidates(blobs: dict[str, bytes]) -> dict:
    # All five recent reports with per-candidate strings. Some reports store a
    # label as 'candidate', and others truncate at 160 characters: hashes must
    # certify full material before evaluation. No guessed reconstruction.
    files = sorted((ROOT / "experiments/next_stage").glob("*report.json"))
    counts, rejected, hits, padding = [], [], [], []
    seen, material_count = set(), 0
    for path in files:
        doc = json.loads(path.read_text())
        records = [r for r in doc.get("records", []) if isinstance(r.get("candidate"), str)]
        if not records:
            continue
        valid = missing = 0
        for record in records:
            value = record["candidate"].encode()
            if O.sha(value).hex() != record.get("sha256"):
                missing += 1
                rejected.append({"report": path.name, "label": record.get("label", record.get("object")),
                                 "reason": "Stored candidate is truncated or a label; cannot reproduce exact bytes"})
                continue
            valid += 1
            if value in seen:
                continue
            seen.add(value)
            material_count += 1
            result = O.evaluate(value, blobs)
            label = f"{path.name}/{record.get('label', '')}"
            if result["direct_hits"] or result["lock_hits"]:
                hits.append({"label": label, "material_hex": value.hex(), **result})
            padding.extend({"label": label, **event} for event in result["padding_only_events"])
        counts.append({"source": hash_file(path), "record_count": len(records),
                       "byte_verified_records": valid, "unrecoverable_records": missing})
    # Restore the truncated full16 family using the existing local pure
    # generator, and verify every value against its previously saved hash.
    path = ROOT / "experiments/next_stage/full_password_synthesis_probe.py"
    spec = importlib.util.spec_from_file_location("historical_synthesis", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rebuilt = module.candidates()
    doc = json.loads(path.with_name("full_password_synthesis_probe_report.json").read_text())
    restored = 0
    for record in doc["records"]:
        value = rebuilt[record["label"]].encode()
        assert O.sha(value).hex() == record["sha256"]
        if value in seen:
            continue
        restored += 1
        seen.add(value)
        material_count += 1
        result = O.evaluate(value, blobs)
        if result["direct_hits"] or result["lock_hits"]:
            hits.append({"label": record["label"], "material_hex": value.hex(), **result})
        padding.extend({"label": record["label"], **event} for event in result["padding_only_events"])
    # Restore binary records whose old 'candidate' field held only a label.
    # Certify the original bytes against all 180 saved hashes before checking
    # the historical password serializations with the expanded verifier.
    binary_path = ROOT / "experiments/next_stage/esrever_binary_probe.py"
    spec = importlib.util.spec_from_file_location("historical_binary", binary_path)
    binary_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(binary_module)
    binary_doc = json.loads(binary_path.with_name("esrever_binary_probe_report.json").read_text())
    decoded = (HERE / "bifid_output.txt").read_text().strip().encode()
    objects = {"bifid570": decoded, "even285": decoded[1::2], "odd285": decoded[0::2],
               "even256": bytes(c for c in decoded[1::2] if c not in b"IO")}
    binary_restored, binary_materials = 0, 0
    for record in binary_doc["records"]:
        data = objects[record["object"]]
        variant = record["variant"]
        if variant == "whole-bit-reverse":
            data = binary_module.reverse_bits_stream(data)
        elif variant == "byte-bit-reverse":
            data = binary_module.reverse_each_byte(data)
        elif variant == "reverse-bytes-bit-reverse":
            data = binary_module.reverse_bits_stream(data[::-1])
        else:
            assert variant == "identity"
        label = record["candidate"]
        if label.startswith("window-"):
            offset = int(label.removeprefix("window-"))
            data = data[offset:offset + 32]
        else:
            assert label == "whole"
        assert len(data) == record["length"] and O.sha(data).hex() == record["sha256"]
        binary_restored += 1
        for form, value in binary_module.forms(data):
            if value in seen:
                continue
            seen.add(value)
            binary_materials += 1
            material_count += 1
            result = O.evaluate(value, blobs)
            full_label = f"{record['object']}/{variant}/{label}/{form}"
            if result["direct_hits"] or result["lock_hits"]:
                hits.append({"label": full_label, "material_hex": value.hex(), **result})
            padding.extend({"label": full_label, **event} for event in result["padding_only_events"])
    assert binary_restored == 180
    return {"purpose": "Add direct scalar checks and the halving target to bounded historical candidates; earlier reported lock/door results are not retroactively replaced",
            "report_counts": counts, "unique_materials": material_count,
            "synthesis_unique_materials_restored": restored,
            "binary_records_restored_and_hash_verified": binary_restored,
            "binary_unique_materials_restored": binary_materials,
            "unrecoverable_record_count_before_restoration": len(rejected),
            "unrecoverable_record_count_after_restoration": 0,
            "unrecoverable_record_examples": rejected[:8], "exact_hits": hits,
            "padding_only_events": len(padding), "padding_examples": padding[:12],
            "source_generator": hash_file(path), "binary_source_generator": hash_file(binary_path)}


def main() -> None:
    # A failed verifier control must stop the investigation before candidates
    # are evaluated. This also makes the three-script workflow reproducible.
    from validate_oracle import main as validate
    validate()
    from bifid_audit import main as audit_bifid
    audit_bifid()
    stages = authenticated_stages()
    print("Authenticated AES/encoding/Beaufort chain reproduced", flush=True)
    matrix, order = canonical_grid()
    prime = prime_audit(matrix, order, stages["architect"])
    print("479 boundary confirmed; conditional null and two zero subsets checked", flush=True)
    followup = bounded_followup(stages)
    replay = replay_saved_candidates(stages["blobs"])
    # A popular quote is printed in a community walkthrough, not in these
    # decrypted creator records. Keep this provenance boundary explicit.
    quote = "The future is fluid. Each act, each decision, and each development creates new possibilities and eliminates others. The future is ours to direct."
    quote_checks = {name: quote.encode() in stages[name]
                    for name in ("phase2", "phase3", "phase32")}
    report = {
        "status": "NOT_SOLVED", "generated_utc": datetime.now(timezone.utc).isoformat(),
        "runtime": {"python": platform.python_version(), "platform": platform.platform()},
        "parents": [hash_file(path) for path in (IMAGE, PHASE_PAGE, SAL_PAGE)],
        "implementation": [hash_file(HERE / name) for name in
                           ("investigate.py", "offline_oracle.py", "validate_oracle.py", "bifid_audit.py")],
        "verifier_controls": hash_file(HERE / "verifier_controls.json"),
        "bifid_audit": hash_file(HERE / "bifid_audit.json"),
        "authenticated_stages": {name: {"length": len(stages[name]), "sha256": O.sha(stages[name]).hex()}
                                 for name in ("phase2", "phase3", "phase32")},
        "architect": {"length": len(stages["architect"]), "sha256": O.sha(stages["architect"].encode()).hex(),
                      "encoding": "Latin-1 glyphs encoded into CP273 (1141 currency difference absent), Beaufort(THEMATRIXHASYOU)"},
        "prime_balance": prime, "bounded_followup": followup, "coverage_replay": replay,
        "salphaseion_literals": sal_literals(),
        "quote_provenance": {"quote": quote, "words": len(re.findall(r"[A-Za-z]+", quote)),
                             "characters_with_punctuation_removed": len(" ".join(re.findall(r"[A-Za-z]+", quote))),
                             "literal_present_in_authenticated_stage_plaintexts": quote_checks,
                             "boundary": "23/140 quote is secondary contextual material from the community walkthrough; it is not printed in the three authenticated plaintexts checked here."},
    }
    (HERE / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "followup_materials": followup["unique_materials"],
                      "followup_exact_hits": len(followup["exact_hits"]),
                      "replay_materials": replay["unique_materials"], "replay_exact_hits": len(replay["exact_hits"]),
                      "report": str(HERE / "report.json")}, indent=2))


if __name__ == "__main__":
    main()
