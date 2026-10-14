"""Use the reproduced headers to replace unresolved public answer tokens.

Two declared recipes only: source-order concatenation and XOR of per-token
SHA256 digests. Both were suggested by existing clue wording/community work.
This probe claims neither recipe is author-authenticated.
"""
from __future__ import annotations
import base64
import json
import re

from probe import HERE, O, inputs


def xor_hashes(parts: list[bytes]) -> bytes:
    out = bytearray(32)
    for part in parts:
        for i, b in enumerate(O.sha(part)):
            out[i] ^= b
    return bytes(out)


def main() -> None:
    data = inputs()
    ta2 = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", data["page"], re.S)[1]
    blobs = {**O.primary_blobs(), "cosmic": base64.b64decode(b"".join(ta2.split()), validate=True)}
    public = [b"matrixsumlist", b"enter", b"lastwordsbeforearchichoice", b"thispassword",
              b"matrixsumlist", b"yourlastcommand", b"secondanswer"]
    # Reproduction controls establish bytes/recipe only, never author intent.
    cosmic_control = O.decrypt(blobs["cosmic"], xor_hashes(public), "md5")
    small_control = O.decrypt(blobs["small"], b"".join(public[:5]), "md5")
    assert cosmic_control is not None and O.sha(cosmic_control).hex() == "4f7a1e4efe4bf6c5581e32505c019657cb7b030e90232d33f011aca6a5e9c081"
    assert small_control is not None and O.sha(small_control).hex() == "1449a2178eea7c0e3fabac8c1ad2afa294be4fc1800c594a025a056e88c626bf"
    answers = {}
    for name in ("KMODEST", "MODEST", "BEMODEST", "YOUWONBEMODEST", "SHAKMODEST"):
        for case, text in (("upper", name), ("lower", name.lower())):
            raw = text.encode()
            answers[f"{name}/{case}/raw"] = raw
            if name != "SHAKMODEST":
                answers[f"{name}/{case}/sha256-hex"] = O.sha(raw).hex().encode()
                answers[f"{name}/{case}/sha256-raw"] = O.sha(raw)
    materials = {}
    constructions = []
    def add_parts(label: str, parts: list[bytes]) -> None:
        constructions.append(dict(label=label, parts_hex=[p.hex() for p in parts]))
        for recipe, value in (("concat", b"".join(parts)), ("xor-sha256-raw", xor_hashes(parts)),
                               ("xor-sha256-hex", xor_hashes(parts).hex().encode())):
            materials.setdefault(value, []).append(label + "/" + recipe)
    for answer_name, answer in answers.items():
        for command in (b"yourlastcommand", b"HASHTHETEXT", b"hashthetext", b"SHA", b"sha256"):
            parts = [*public[:5], command, answer]
            add_parts(f"public-order/command={command.decode()}/answer={answer_name}", parts)
        for first in (b"YOUWON", b"youwon"):
            for hint in (b"matrixsumlist", b"HASHTHETEXT", b"hashthetext"):
                parts = [first, b"matrixsumlist", answer, b"lastwordsbeforearchichoice",
                         b"thispassword", O.sha(hint).hex().encode(), b"enter"]
                add_parts(f"source-order/lead={first.decode()}/firsthint={hint.decode()}/tail={answer_name}", parts)
    records = []
    structured = []
    for raw, labels in materials.items():
        result = O.evaluate(raw, blobs)
        record = dict(labels=labels, material_hex=raw.hex(), sha256=O.sha(raw).hex(), **result)
        for event in result["padding_only_events"]:
            passwords = {"direct": raw, "sha256-hex": O.sha(raw).hex().encode(), "sha256-raw": O.sha(raw)}
            plain = O.decrypt(blobs[event["blob"]], passwords[event["password_form"]], event["kdf"])
            assert plain is not None
            ratio = sum(c in (9, 10, 13) or 32 <= c <= 126 for c in plain) / max(len(plain), 1)
            event["ascii_fraction"] = ratio
            event["prefix_hex"] = plain[:32].hex()
            if ratio >= .9 or plain.startswith((b"Salted__", b"U2FsdGVk", b"PK\x03\x04", b"\x1f\x8b", b"-----BEGIN")):
                structured.append(dict(labels=labels, event=event, plaintext_hex=plain.hex()))
        records.append(record)
    report = dict(scope="Twenty-six new header answers as raw/hash forms; 11 named token resolutions per answer; concatenation or per-token SHA256 XOR. Corrected byte-preserving oracle on all three primary envelopes and both prizes/serializations. Only named recipes, no permutations or separator search.",
                  known_route_controls="PASS, establishes published bytes only", constructions=constructions,
                  unique_materials=len(records), exact_hits=[r for r in records if r["direct_hits"] or r["lock_hits"]],
                  structured_plaintexts=structured,
                  padding_only_events=sum(len(r["padding_only_events"]) for r in records), records=records)
    (HERE / "header_password_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("unique_materials", "exact_hits", "structured_plaintexts", "padding_only_events")}, indent=2))


if __name__ == "__main__":
    main()
