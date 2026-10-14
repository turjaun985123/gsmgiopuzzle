"""Source-aware cutting and literal prime-mask continuation, offline only."""
from __future__ import annotations
import base64
import json
import re

from endpoint_probe import HERE, ROOT, O, B, inputs, digest, diagnostics


def main() -> None:
    x = inputs()
    decoded, square = x["decoded"], x["square"]
    original = x["compact"][195:765].upper()
    source = B.encode(decoded[98:], square)
    assert source == original[49:285] + original[334:570]
    assert len(source) == 472 and set(source) == set("ABCDEFGHI")
    assert B.decode(source, square) == decoded[98:]
    joined = B.encode(decoded[:7] + decoded[98:], square)
    outside = [{"index":i, "symbol":c} for i, c in enumerate(joined) if c not in "ABCDEFGHI"]
    assert len(outside) == 148
    digits = "".join(str(ord(c)-64) for c in source).encode()
    materials = {
        "source-uppercase": source.encode(), "source-lowercase": source.lower().encode(),
        "BTCSEED-source-uppercase": ("BTCSEED" + source).encode(),
        "btcseed-source-lowercase": ("btcseed" + source.lower()).encode(),
        "literal-digits1to9": digits, "BTCSEED-digits1to9":b"BTCSEED"+digits,
        "btcseed-digits1to9":b"btcseed"+digits,
    }
    bits = [int(c in "BCEG") for c in source]
    assert bits == [int(c in b"2357") for c in digits]
    for direction, bs in (("forward",bits), ("reverse",bits[::-1])):
        for complement in (False,True):
            values = [b ^ complement for b in bs]
            raw = B.packed(values)
            text = "".join(map(str,values)).encode()
            assert len(raw) == 59 and raw == int(text,2).to_bytes(59,"big")
            if complement:
                assert raw == bytes(v^255 for v in B.packed(bs))
            if direction == "reverse":
                other = B.packed([b ^ complement for b in bits])
                assert raw == other[::-1].translate(O.BITREV)
            stem = f"prime-mask/{direction}/complement{int(complement)}"
            materials[stem+"/packed"] = raw
            materials[stem+"/ascii-bits"] = text
    assert len(set(materials.values())) == len(materials) == 15
    ta2 = re.findall(rb"<textarea[^>]*>(.*?)</textarea>",x["page"],re.S)[1]
    blobs = {**O.primary_blobs(), "cosmic":base64.b64decode(b"".join(ta2.split()),validate=True)}
    records, structured = [], []
    for label, raw in materials.items():
        record = dict(label=label, material_hex=raw.hex(), sha256=digest(raw), **O.evaluate(raw,blobs))
        passwords = {"direct":raw, "sha256-raw":O.sha(raw), "sha256-hex":O.sha(raw).hex().encode()}
        for event in record["padding_only_events"]:
            plain = O.decrypt(blobs[event["blob"]],passwords[event["password_form"]],event["kdf"])
            assert plain is not None
            event["diagnostics"] = diagnostics(plain)
            if event["diagnostics"]["structured"]:
                structured.append(dict(label=label,event=event))
        records.append(record)
    (HERE/"source472.txt").write_text(source+"\n")
    (HERE/"prime472.txt").write_text("".join(map(str,bits))+"\n")
    report = dict(primary_sha256=digest(x["page"]), protocol_sha256=digest((HERE/"SOURCE_PROTOCOL.md").read_bytes()),
                  source_spans_zero_based_half_open=[[49,285],[334,570]],
                  source_length=len(source), source_sha256=digest(source.encode()),
                  source_inverse="PASS", source_roundtrip="PASS",
                  joined479_reencoded_outside_source_count=len(outside),
                  joined479_reencoded_outside_source_symbols=sorted(set(c["symbol"] for c in outside)),
                  joined479_reencoded_outside_source_positions=outside,
                  packed_prime_mask_bytes=59, prime_digit_values=[2,3,5,7], prime_source_symbols="BCEG",
                  independent_integer_packing="PASS", reversal_identity="PASS", complement_identity="PASS",
                  unique_materials=len(records), exact_hits=[r for r in records if r["direct_hits"] or r["lock_hits"]],
                  padding_only_events=sum(len(r["padding_only_events"]) for r in records),
                  structured_plaintexts=structured, records=records)
    (HERE/"source_report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:report[k] for k in ("source_spans_zero_based_half_open","source_inverse",
                     "source_roundtrip","joined479_reencoded_outside_source_count","unique_materials",
                     "exact_hits","padding_only_events","structured_plaintexts")},indent=2))


if __name__ == "__main__":
    main()
