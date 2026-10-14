"""Prime-indexed byte bits selected by the paired Bifid odd rail, offline."""
from __future__ import annotations
import base64
import itertools
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/071-endpoint-instructions-2026-10-14"))
from endpoint_probe import O, B, inputs, digest, diagnostics

FRAMES = ("msb7", "msb8", "lsb")


def select(values: list[int], selector: str, assignment: dict[str,int], frame: str) -> list[int]:
    assert len(values) == len(selector) and max(values) < 128
    shifts = {c:(7-p if frame == "msb7" else 8-p if frame == "msb8" else p-1)
              for c,p in assignment.items()}
    result = [(v >> shifts[s]) & 1 for v,s in zip(values,selector)]
    for value, state, bit in zip(values,selector,result):
        p = assignment[state]
        ref = format(value,"07b")[p-1] if frame == "msb7" else format(value,"08b")[p-1] if frame == "msb8" else format(value,"08b")[-p]
        assert bit == int(ref)
    return result


def controls() -> dict:
    selector = "BCDE" * 64
    values = [ord("A")] * 256
    assignment = dict(zip("BCDE",(2,3,5,7)))
    bits = select(values,selector,assignment,"lsb")
    assert bits == [0,0,0,1]*64
    key = B.packed(bits)
    assert key == bytes.fromhex("11"*32)
    assert len({bit for bit in bits}) == 2  # impossible for a static map of A
    from bip_utils import Secp256k1PrivateKey, P2PKHAddrEncoder, P2PKHPubKeyModes
    pub = Secp256k1PrivateKey.FromBytes(key).PublicKey()
    targets = {}
    for label, mode in (("compressed",P2PKHPubKeyModes.COMPRESSED),("uncompressed",P2PKHPubKeyModes.UNCOMPRESSED)):
        addr = P2PKHAddrEncoder.EncodeKey(pub,net_ver=b"\x00",pub_key_mode=mode)
        targets[addr] = "control:"+label
    hits = O.gate(key,targets)
    assert {hit["serialization"] for hit in hits} == {"compressed","uncompressed"}
    for frame in FRAMES:
        select(values,selector,assignment,frame)
    return dict(dynamic_same_letter_plant="PASS",independent_bit_string_indexing="PASS on every material",
                independent_address_controls=hits)


def main() -> None:
    checks = controls()
    x = inputs()
    payload, selector, square = x["payload"], x["selector"], x["square"]
    alpha = "".join(sorted(set(payload)))
    maps = {
        "ascii-upper":[ord(c) for c in payload], "ascii-lower":[ord(c.lower()) for c in payload],
        "A0Z25":[ord(c)-65 for c in payload], "A1Z26":[ord(c)-64 for c in payload],
        "rank0":[alpha.index(c) for c in payload], "rank1":[alpha.index(c)+1 for c in payload],
        "square0":[square.index(c) for c in payload], "square1":[square.index(c)+1 for c in payload],
    }
    materials = {}
    for permutation in itertools.permutations((2,3,5,7)):
        assignment = dict(zip("BCDE",permutation))
        for mapname, values in maps.items():
            for frame in FRAMES:
                original_bits = select(values,selector,assignment,frame)
                for reverse in (False,True):
                    bits = original_bits[::-1] if reverse else original_bits
                    for complement in (False,True):
                        actual = [bit ^ complement for bit in bits]
                        raw = B.packed(actual)
                        text = "".join(map(str,actual)).encode()
                        assert raw == int(text,2).to_bytes(32,"big")
                        if reverse:
                            forward = B.packed([bit ^ complement for bit in original_bits])
                            assert raw == forward[::-1].translate(O.BITREV)
                        if complement:
                            assert raw == bytes(c^255 for c in B.packed(bits))
                        label=f"{''.join(map(str,permutation))}/{mapname}/{frame}/reverse{int(reverse)}/complement{int(complement)}"
                        for kind, value in (("packed",raw),("hex",raw.hex().encode()),("bit-text",text)):
                            materials.setdefault(value,[]).append(label+"/"+kind)
    previous = {}
    bindings = []
    for folder, name in (("070-binary-partitions-2026-10-13","predicate_report.json"),
                         ("070-binary-partitions-2026-10-13","coupled_report.json"),
                         ("071-endpoint-instructions-2026-10-14","source_report.json")):
        path = ROOT / "experiments" / folder / name
        bindings.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(path.read_bytes())))
        for record in json.loads(path.read_text())["records"]:
            previous.setdefault(bytes.fromhex(record["material_hex"]),[]).append(str(path.relative_to(ROOT)))
    ta2 = re.findall(rb"<textarea[^>]*>(.*?)</textarea>",x["page"],re.S)[1]
    blobs = {**O.primary_blobs(),"cosmic":base64.b64decode(b"".join(ta2.split()),validate=True)}
    fresh, overlaps, structured = [], [], []
    for raw, labels in materials.items():
        if raw in previous:
            overlaps.append(dict(labels=labels,material_hex=raw.hex(),prior_reports=previous[raw]))
            continue
        record = dict(labels=labels,material_hex=raw.hex(),sha256=digest(raw), **O.evaluate(raw,blobs))
        passwords = {"direct":raw,"sha256-raw":O.sha(raw),"sha256-hex":O.sha(raw).hex().encode()}
        for event in record["padding_only_events"]:
            plain = O.decrypt(blobs[event["blob"]],passwords[event["password_form"]],event["kdf"])
            assert plain is not None
            event["diagnostics"] = diagnostics(plain)
            if event["diagnostics"]["structured"]:
                structured.append(dict(labels=labels,event=event))
        fresh.append(record)
    report = dict(primary_sha256=digest(x["page"]),protocol_sha256=digest((HERE/"PROTOCOL.md").read_bytes()),
                  payload_sha256=digest(payload.encode()),selector_sha256=digest(selector.encode()),
                  controls=checks,numeric_maps=maps,frames=list(FRAMES),
                  labeled_materials=sum(len(labels) for labels in materials.values()),
                  unique_materials=len(materials),previously_tested=len(overlaps),fresh_materials=len(fresh),
                  prior_report_bindings=bindings,overlaps=overlaps,structured_plaintexts=structured,
                  exact_hits=[r for r in fresh if r["direct_hits"] or r["lock_hits"]],
                  padding_only_events=sum(len(r["padding_only_events"]) for r in fresh),records=fresh)
    assert report["labeled_materials"] == 6912
    (HERE/"selector_report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("labeled_materials","unique_materials","previously_tested",
                     "fresh_materials","structured_plaintexts","exact_hits","padding_only_events")},indent=2))


if __name__ == "__main__":
    main()
