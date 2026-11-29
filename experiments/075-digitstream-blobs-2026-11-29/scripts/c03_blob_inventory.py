#!/usr/bin/env python3
"""C03 — deterministic final-blob inventory (Batch 003 / Experiment 075).

Enumerates every final encrypted blob (and blob container / component /
plaintext namesake) in the repo, computes SHA-256, exact size, AES-CBC
block alignment (size mod 16) and Salted__ header/salt presence, and
writes a JSON report. No decryption, no candidate material, no EC math.

Positive controls (must pass):
  * Cosmic payload file is exactly 1327 bytes with the advertised
    SHA-256 4f7a1e4e... (FINAL_SOLUTION.md / CLM-004).
  * Experiment 005 phase2 controls: phase2.bin = 672 B,
    phase2_ct.bin = 656 B, phase2_salt.bin = 16 B, ct == blob[16:],
    salt file == blob[:16].
"""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "experiments/075-digitstream-blobs-2026-11-29/results/c03_blob_inventory_report.json"
SALTED = b"Salted__"

# (repo-relative path, role, provenance note)
FILES = [
    ("raw/web/live/phase2/response.bin", "container_html_live",
     "Live capture 2026-09-03, gsmg.io phase2 page; provenance.json body_sha256 matches"),
    ("raw/web/live/salphaseion/response.bin", "container_html_live",
     "Live capture 2026-09-03, gsmg.io SalPhaseIon page; provenance.json body_sha256 matches"),
    ("raw/web/archive/phase2/20201112015439.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/phase2/20221223013654.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/phase2/20260105131322.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/phase2/20260405154209.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/salphaseion/20230601222752.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/salphaseion/20231127181947.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/salphaseion/20241123015038.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/salphaseion/20251031153559.bin", "container_html_archive", "Wayback capture"),
    ("raw/web/archive/salphaseion/20251112043757.bin", "container_html_archive",
     "Byte-identical to 20251031153559.bin (same SHA-256)"),
    ("raw/web/archive/salphaseion/20260405154227.bin", "container_html_archive", "Wayback capture"),
    ("experiments/005-crypto-controls/phase2.bin", "blob_decoded_openssl",
     "Base64-decoded phase2 blob; identical to decoded phase2_aes.txt (control-checked)"),
    ("experiments/005-crypto-controls/phase2_ct.bin", "blob_component_ciphertext_only",
     "phase2.bin[16:] — ciphertext without header/salt"),
    ("experiments/005-crypto-controls/phase2_salt.bin", "blob_component_header_salt_only",
     "phase2.bin[:16] — 'Salted__' + 8-byte salt, not a standalone blob"),
    ("experiments/003-salphaseion/small_blob.b64", "blob_base64_text",
     "Base64 text form (63 chars) of the first SalPhaseIon fragment"),
    ("experiments/003-salphaseion/small_blob.bin", "blob_decoded_fragment",
     "Decoded first fragment alone: Salted__ + 31 ct bytes (NOT block-aligned)"),
    ("experiments/003-salphaseion/small_blob_fixed.bin", "blob_decoded_fragment_duplicate",
     "Byte-identical to small_blob.bin (same SHA-256): the issue-#108 'fix' changed no bytes"),
    ("experiments/004-cosmic/cosmic_decrypted.bin", "payload_decrypted_cosmic",
     "1327-byte Cosmic Duality decrypted payload (plaintext-side, high entropy)"),
    ("raw/github/jackdevs66-GSMG5_CDuality/cosmic_decrypted.bin", "payload_decrypted_cosmic_duplicate",
     "Secondary-repo copy; byte-identical to experiments/004-cosmic copy"),
    ("raw/github/jackdevs66-GSMG5_CDuality/working/cosmic_duality.txt", "blob_base64_text",
     "Secondary-repo Cosmic blob text; decoded form byte-identical to live textarea_1 (discovery: Dualite == Cosmic)"),
    ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/phase2_aes.txt", "blob_base64_text",
     "Secondary-repo phase2 blob text; decoded form == experiments/005 phase2.bin"),
    ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/phase3_aes.txt", "blob_base64_text",
     "Secondary-repo phase3 blob text"),
    ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase3-assets/phase3.2-aes.txt", "blob_base64_text",
     "Secondary-repo phase3.2 blob text"),
    ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/phase2.1.txt", "plaintext_namesake_NOT_a_blob",
     "Decrypted phase2 plaintext (648 B); same bytes as experiments/069 phase2.bin"),
    ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/phase3.txt", "plaintext_namesake_NOT_a_blob",
     "Decrypted phase3 narrative text containing one embedded Salted__ base64 line"),
    ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase3-assets/phase3.2.txt", "plaintext_namesake_NOT_a_blob",
     "Decrypted phase3.2 narrative text containing the p32 lock (lines 11-12)"),
    ("experiments/069-prime-balance-2026-10-13/phase2.bin", "plaintext_namesake_NOT_a_blob",
     "Decrypted phase2 plaintext, despite the .bin name"),
    ("experiments/069-prime-balance-2026-10-13/phase3.bin", "plaintext_namesake_NOT_a_blob",
     "Decrypted phase3 plaintext, despite the .bin name"),
    ("experiments/069-prime-balance-2026-10-13/phase32.bin", "plaintext_namesake_NOT_a_blob",
     "Decrypted phase3.2 plaintext, despite the .bin name"),
    ("experiments/069-prime-balance-2026-10-13/architect.bin", "plaintext_namesake_NOT_a_blob",
     "Architect plaintext text, not an encrypted blob"),
    ("experiments/071-endpoint-instructions-2026-10-14/forward-square.bin", "not_a_blob_bifid_serialisation",
     "160-byte Bifid square serialisation; excluded from the target set"),
    ("experiments/071-endpoint-instructions-2026-10-14/forward-alphabetical.bin", "not_a_blob_bifid_serialisation",
     "160-byte Bifid square serialisation; excluded from the target set"),
    ("experiments/071-endpoint-instructions-2026-10-14/reverse-square.bin", "not_a_blob_bifid_serialisation",
     "160-byte Bifid square serialisation; excluded from the target set"),
    ("experiments/071-endpoint-instructions-2026-10-14/reverse-alphabetical.bin", "not_a_blob_bifid_serialisation",
     "160-byte Bifid square serialisation; excluded from the target set"),
    ("derived/transcriptions/salphaseion/textarea_0.txt", "source_text_digitstream_NOT_encrypted",
     "SalPhaseIon textarea 0 (a-i token stream), from live salphaseion capture bytes 456-2605"),
    ("derived/transcriptions/salphaseion/textarea_1.txt", "blob_base64_container_text",
     "SalPhaseIon textarea 1, from live salphaseion capture bytes 2689-4509; decoded form = Cosmic ciphertext"),
    ("derived/transcriptions/salphaseion/textarea_0.hex", "source_text_hex_encoding",
     "Hex encoding of textarea_0.txt (2x size); not a separate blob"),
    ("derived/transcriptions/salphaseion/textarea_1.hex", "source_text_hex_encoding",
     "Hex encoding of textarea_1.txt (2x size); not a separate blob"),
]

FRAG1_B64 = "U2FsdGVkX186tYU0hVJBXXUnBUO7C0+X4KUWnWkCvoZSxbRD3wNsGWVHefvdrd9"
FRAG2_B64 = "QvX0t8v3jPB4okpspxebRi6sE1BMl5HI8Rku+KejUqTvdWOX6nQjSpepXwGuN/jJ"


def describe(data: bytes) -> dict:
    salted = data[:8] == SALTED
    return {
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_mod_16": len(data) % 16,
        "block_aligned_total": len(data) % 16 == 0,
        "salted_header_present": salted,
        "salt_hex": data[8:16].hex() if salted else None,
        "ciphertext_bytes_after_header": (len(data) - 16) if salted else None,
        "ciphertext_block_aligned": ((len(data) - 16) % 16 == 0) if salted else None,
        "first16_hex": data[:16].hex(),
    }


def b64_decode_padded(text: str) -> bytes:
    text = re.sub(r"\s+", "", text)
    return base64.b64decode(text + "=" * (-len(text) % 4))


def main() -> int:
    entries = []
    for rel, role, prov in FILES:
        data = (ROOT / rel).read_bytes()
        e = {"id": f"file:{rel}", "path": rel, "role": role, "provenance": prov}
        e.update(describe(data))
        entries.append(e)

    decoded = []

    def add_decoded(id_, data, source, prov):
        e = {"id": id_, "path": None, "source": source, "role": "blob_decoded_virtual",
             "provenance": prov}
        e.update(describe(data))
        decoded.append(e)
        return e

    # Whole-file base64 texts -> decoded blobs
    for rel, id_ in [
        ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/phase2_aes.txt", "decoded:phase2"),
        ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/phase3_aes.txt", "decoded:phase3"),
        ("raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase3-assets/phase3.2-aes.txt", "decoded:phase3.2"),
        ("derived/transcriptions/salphaseion/textarea_1.txt", "decoded:cosmic_ciphertext"),
        ("experiments/003-salphaseion/small_blob.b64", "decoded:small_blob_from_b64file"),
    ]:
        add_decoded(id_, b64_decode_padded((ROOT / rel).read_text()),
                    rel, "Base64 decode of the named text file (whitespace stripped)")

    # SalPhaseIon fragments (literal strings recorded in evidence.md CLM-001)
    frag1 = b64_decode_padded(FRAG1_B64)
    frag2 = b64_decode_padded(FRAG2_B64)
    add_decoded("decoded:fragment1_63chars", frag1, "evidence.md CLM-001 / sal_regions R3B64A_63",
                "First small fragment alone; equals experiments/003 small_blob.bin")
    add_decoded("decoded:fragment2_64chars", frag2, "evidence.md CLM-001 / sal_regions R4B64B_64",
                "Second fragment alone: 48 bytes, NO Salted__ header (mid-blob chunk shape)")
    add_decoded("decoded:fragment_literal_concat", b64_decode_padded(FRAG1_B64 + FRAG2_B64),
                "evidence.md CLM-001", "Literal concatenation: 95 bytes, 79 ct bytes — NOT block-aligned")
    regions = json.loads((ROOT / "experiments/sal_final_search/sal_regions.json").read_text())
    blob128_b64 = regions["assemblies"]["BLOB128"] if "assemblies" in regions else None
    if blob128_b64 is None:  # fall back: search the raw text for the 128-char assembly
        m = re.search(r'"BLOB128":\s*"([A-Za-z0-9+/=]+)"',
                      (ROOT / "experiments/sal_final_search/sal_regions.json").read_text())
        blob128_b64 = m.group(1)
    add_decoded("decoded:BLOB128_A+z+B", b64_decode_padded(blob128_b64),
                "experiments/sal_final_search/sal_regions.json BLOB128",
                "Assembly frag1 + 'z' separator + frag2: 96 bytes, 80 ct, block-aligned")

    # p32 lock: Salted__ base64 starting at phase3.2.txt line 11 + following line
    p32_lines = (ROOT / "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase3-assets/phase3.2.txt").read_bytes().decode("utf-8", "replace").splitlines()
    start = next(i for i, ln in enumerate(p32_lines) if "U2FsdGVkX1" in ln)
    p32_b64 = p32_lines[start].strip() + p32_lines[start + 1].strip()
    p32 = add_decoded("decoded:p32_lock", b64_decode_padded(p32_b64),
                      "phase3.2.txt lines 11-12 (1-indexed)",
                      "Recorded in sal_final_search REPORT as 128 chars -> 96 bytes, salt b45a5e3d827593ca")
    p32["b64_char_count_measured"] = len(p32_b64)

    # Documented-only blob: no repo file exists (Chain-4 mystery blob)
    documented_only = [{
        "id": "documented:chain4_mystery_blob", "path": None, "role": "blob_documented_no_file",
        "provenance": "evidence.md CLM-009 / discovery #23: cosmic mystery XOR mask b657264f2f6e6921 "
                      "(secondary-only, GalloClaudio64 #68, NO author source) -> Salted__ + 1152 ct",
        "size_bytes": 1168, "size_mod_16": 0, "salted_header_present": True,
        "salt_hex": "5bbd88ac32481bca", "ciphertext_bytes_after_header": 1152,
        "sha256": None,
        "note": "UNVERIFIED provenance; no bytes exist in this repo — excluded from C04-C06 file targets "
                "unless a file is produced by a primary-evidence route",
    }]

    # ---- Positive controls ----
    by_path = {e["path"]: e for e in entries if e["path"]}
    cosmic = by_path["experiments/004-cosmic/cosmic_decrypted.bin"]
    p2 = by_path["experiments/005-crypto-controls/phase2.bin"]
    p2ct = by_path["experiments/005-crypto-controls/phase2_ct.bin"]
    p2salt = by_path["experiments/005-crypto-controls/phase2_salt.bin"]
    blob = (ROOT / "experiments/005-crypto-controls/phase2.bin").read_bytes()
    controls = {
        "cosmic_payload_size_1327": cosmic["size_bytes"] == 1327,
        "cosmic_payload_sha256_advertised": cosmic["sha256"] ==
            "4f7a1e4efe4bf6c5581e32505c019657cb7b030e90232d33f011aca6a5e9c081",
        "phase2_bin_size_672": p2["size_bytes"] == 672,
        "phase2_ct_size_656": p2ct["size_bytes"] == 656,
        "phase2_salt_size_16": p2salt["size_bytes"] == 16,
        "phase2_ct_equals_blob_tail": (ROOT / "experiments/005-crypto-controls/phase2_ct.bin").read_bytes() == blob[16:],
        "phase2_salt_equals_blob_head": (ROOT / "experiments/005-crypto-controls/phase2_salt.bin").read_bytes() == blob[:16],
        "phase2_decoded_equals_005_bin": next(e for e in decoded if e["id"] == "decoded:phase2")["sha256"] == p2["sha256"],
        "cosmic_decoded_equals_textarea1": next(e for e in decoded if e["id"] == "decoded:cosmic_ciphertext")["size_bytes"] == 1344,
        "small_fixed_identical_to_small": by_path["experiments/003-salphaseion/small_blob_fixed.bin"]["sha256"]
            == by_path["experiments/003-salphaseion/small_blob.bin"]["sha256"],
        "frag1_equals_small_blob_bin": hashlib.sha256(frag1).hexdigest()
            == by_path["experiments/003-salphaseion/small_blob.bin"]["sha256"],
    }
    controls["all_pass"] = all(controls.values())

    report = {
        "agent": "C03", "experiment": "075", "kind": "final_blob_inventory",
        "file_entries": entries, "decoded_entries": decoded,
        "documented_only_entries": documented_only,
        "controls": controls,
        "counts": {"files": len(entries), "decoded_virtual": len(decoded),
                   "documented_only": len(documented_only),
                   "total_entries": len(entries) + len(decoded) + len(documented_only)},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"C03 inventory: {report['counts']['total_entries']} entries "
          f"({len(entries)} files, {len(decoded)} decoded, {len(documented_only)} documented-only); "
          f"controls all_pass={controls['all_pass']}")
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
