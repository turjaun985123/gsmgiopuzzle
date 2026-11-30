"""F07 (Batch 006 / Experiment 078): key-material readings.

The union subsequence and the deeper residue subsequences localised
in 077 E08 (class-B/D positions at residues 25 mod 32, 22 mod 32 and
54 mod 64, on the full256 and after_Z objects) are tested as AES
password material against the 6 distinct block-aligned Salted__
ciphertexts of the C03 inventory (075), using ONLY the established
OpenSSL EVP form:

  OpenSSL Salted__ AES-256-CBC with EVP_BytesToKey, digest md5 or sha256
  (the only two EVP digests established in-repo: Phase 2 used EVP sha256
  with password = sha256("causality") hex string; Cosmic used EVP md5 --
  see experiments/075-digitstream-blobs-2026-11-29/scripts/
  c04_digitstream_decrypt.py, whose machinery the predecessor probe
  077 E07 copied, and which this file copies in turn).

Materials (3 forms per subsequence, 8 subsequences = 24 materials):
  (i)   the subsequence ASCII bytes as password;
  (ii)  sha256(subsequence) hex string, as ASCII password (the Phase 2
        password form);
  (iii) the A1Z26 digit string of the subsequence (A=1..Z=26, decimal
        values concatenated with no separator or padding), as ASCII
        password.

Subsequences (8): objects full256 (all 256 payload positions) and
after_Z (the 211 positions after the sole Z, original indices NOT
reset -- column/residue of a position is taken from its original
index, exactly as in 072/076/077), each under 4 sets:

  union            -- the F04 union set: positions whose original
                      index mod 16 is in {4,9} (Batch 004 columns), OR
                      whose aligned selector is in {B,D} (Batch 004
                      classes), OR which are class-B/D positions with
                      original index = 25 mod 32, OR class-B/D
                      positions with original index = 22 mod 32, OR
                      class-B/D positions with original index = 54
                      mod 64 (Batch 005 residues); letters taken in
                      position order. (The three residue terms are
                      subsets of the classes term by construction; the
                      union is written out in full so the script
                      follows the F04 definition literally.)
  res25_mod32      -- class-B/D positions with index = 25 mod 32 only.
  res22_mod32      -- class-B/D positions with index = 22 mod 32 only.
  res54_mod64      -- class-B/D positions with index = 54 mod 64 only.

Payload and selector are taken from experiments/
072-prime-bit-selector-2026-10-14/order_report.json ("payload" +
"selector"), the same source 076 D02 and 077 E07 used.

Attempts: 24 materials x 6 blobs x 2 EVP digests (md5, sha256) = 288.
Per attempt the report records: blob id, material id (the material
itself is recorded as a hash only), digest, padding_valid (strict
PKCS#7), and -- when padding is valid -- the result of the repo
plaintext gate (copied verbatim from 075 C04 via 077 E07). Gate passes
are counted; a gate-passing plaintext is recorded by sha256 and length
only.

NO oracle checks are performed: decryption outputs are plaintext
candidates, not key material. If a gate-passing plaintext appears, the
CI report records its sha256/length and a reviewer routes it.

Controls (both must pass before candidate attempts are counted; any
failure aborts with exit 1):
  1. Known Phase-2 decrypt: the phase2 blob with password
     sha256("causality") hex string + EVP sha256 must decrypt with
     valid padding to the known Phase-2 plaintext -- length 648 and
     sha256 e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a,
     as recorded in 075 C04's report (controls.phase2_known_decrypt:
     plaintext_length 648, plaintext_sha256 e2f9dd65...593a) and in the
     C03 inventory (the decrypted-phase2 plaintext file entry
     raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/
     phase2.1.txt, 648 B, same sha256; identical bytes in
     experiments/069-prime-balance-2026-10-13/phase2.bin).
  2. Planted control: a known gate-passing plaintext is encrypted
     in-script under EVP sha256 with one of this batch's materials
     (full256/union, form (i)), then decrypted back; recovery must
     be byte-exact and the recovered text must pass the plaintext gate.

Report hygiene: hashes and counts only. No subsequence, material,
password, key, or decrypted output is written to the report or printed
(the subsequence strings ARE material form (i), so they are recorded
by length + sha256 only).

Deterministic, stdlib + the cryptography library only (cryptography is
a declared pyproject.toml dependency, >=42,<48, and is the route 075
C04 uses for AES). No network, no timestamps. Run only in CI.
Writes experiments/078-parity-residues-2026-11-30/results/
f07_key_material_report.json and prints a one-line summary.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = Path(__file__).resolve().parents[3]
EXP_DIR = Path(__file__).resolve().parents[1]
OUT = EXP_DIR / "results" / "f07_key_material_report.json"
ORDER_REPORT = (
    ROOT / "experiments" / "072-prime-bit-selector-2026-10-14"
    / "order_report.json"
)
REGIONS = ROOT / "experiments" / "sal_final_search" / "sal_regions.json"

DIGESTS = ("md5", "sha256")

EXPECTED_COUNTS = {
    "subsequences": 8,
    "materials": 24,
    "blobs": 6,
    "digests": 2,
    "attempts": 288,
}

# Known Phase-2 plaintext (see module docstring for sources).
PHASE2_PLAINTEXT_LENGTH = 648
PHASE2_PLAINTEXT_SHA256 = (
    "e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a"
)

PLANTED_SALT = b"F07PLANT"  # exactly 8 bytes, fixed for determinism
PLANTED_PLAINTEXT = (
    b"This is a planted control message for the digit stream decryption "
    b"probe, and it contains ordinary English words so that the "
    b"structured plaintext scoring gate can recognise sustained readable "
    b"text when the correct key is used to open the sealed message."
)

# A04 (073) plaintext scoring constants, copied verbatim from 075 C04.
ENGLISH_DIGRAPHS = {
    "TH", "HE", "IN", "ER", "AN", "RE", "ON", "AT", "EN", "ND",
    "TI", "ES", "OR", "TE", "OF", "ED", "IS", "IT", "AL", "AR",
    "ST", "TO", "NT", "NG", "SE", "HA", "AS", "OU", "IO", "LE",
}
VOWELS = set("AEIOU")
DIGRAPH_GATE_MIN = 40
VOWEL_RATIO_GATE_MIN = 0.35
VOWEL_RATIO_GATE_MAX = 0.50
MIN_LETTERS_FOR_GATE = 50

MAGICS = {
    "openssl": b"Salted__",
    "zip": b"PK\x03\x04",
    "gzip": b"\x1f\x8b",
    "pem": b"-----BEGIN",
    "png": b"\x89PNG\r\n\x1a\n",
    "pdf": b"%PDF-",
}


def fail(message: str) -> None:
    raise SystemExit(f"F07 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- established in-repo crypto forms (copied from 075 C04 via 077 E07,
#     which copied them from scripts/crypto_vectors.py and
#     scripts/reproduce_public_claims.py; no new KDF is introduced) ---


def evp_bytes_to_key(password: bytes, salt: bytes, digest: str) -> tuple[bytes, bytes]:
    d = b""
    block = b""
    while len(d) < 48:
        h = hashlib.new(digest)
        h.update(block + password + salt)
        block = h.digest()
        d += block
    return d[:32], d[32:48]


def aes_cbc_decrypt(key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return decryptor.update(ciphertext) + decryptor.finalize()


def aes_cbc_encrypt(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return encryptor.update(plaintext) + encryptor.finalize()


def pkcs7_pad(data: bytes) -> bytes:
    p = 16 - (len(data) % 16)
    return data + bytes([p]) * p


def strict_unpad(raw: bytes) -> bytes | None:
    """071 endpoint_probe unpad rule, verbatim semantics (via 075 C04)."""
    if not raw:
        return None
    p = raw[-1]
    return raw[:-p] if 1 <= p <= 16 and raw[-p:] == bytes([p]) * p else None


# --- plaintext gate: 071 diagnostics + 073 A04 letter scoring,
#     copied verbatim from 075 C04 ---


def plaintext_gate(body: bytes) -> dict:
    printable = sum(1 for c in body if c in (9, 10, 13) or 32 <= c <= 126)
    printable_ratio = printable / max(1, len(body))
    sustained = len(body) >= 64 and printable_ratio >= 0.9
    magic_hits = [name for name, magic in MAGICS.items() if body.startswith(magic)]
    is_json = False
    try:
        parsed = json.loads(body)
        is_json = isinstance(parsed, (dict, list))
    except (UnicodeDecodeError, ValueError):
        pass
    structured_071 = bool(sustained or magic_hits or is_json)

    letters = "".join(
        chr(c) for c in body if 65 <= c <= 90 or 97 <= c <= 122
    ).upper()
    if len(letters) >= 2:
        digraph_count = sum(
            1 for i in range(len(letters) - 1)
            if letters[i:i + 2] in ENGLISH_DIGRAPHS
        )
        vowel_ratio = sum(1 for ch in letters if ch in VOWELS) / len(letters)
    else:
        digraph_count = 0
        vowel_ratio = 0.0
    a04_pass = bool(
        len(letters) >= MIN_LETTERS_FOR_GATE
        and digraph_count >= DIGRAPH_GATE_MIN
        and VOWEL_RATIO_GATE_MIN <= vowel_ratio <= VOWEL_RATIO_GATE_MAX
    )
    return {
        "length": len(body),
        "printable_ratio": printable_ratio,
        "sustained_printable_071": sustained,
        "magic_hits": magic_hits,
        "structured_json": is_json,
        "structured_071": structured_071,
        "letter_count": len(letters),
        "digraph_count": digraph_count,
        "vowel_ratio": vowel_ratio,
        "a04_letter_gate_pass": a04_pass,
        "gate_pass": bool(structured_071 and a04_pass),
    }


# --- union / residue subsequences: payload/selector from
#     order_report.json, objects and sets exactly as declared in the
#     module docstring ---

SET_NAMES = (
    "union",
    "res25_mod32",
    "res22_mod32",
    "res54_mod64",
)


def set_keeps(set_name: str, index: int, selector_ch: str) -> bool:
    col = index % 16
    in_classes = selector_ch in ("B", "D")
    if set_name == "union":
        return (
            col in (4, 9)
            or in_classes
            or (in_classes and index % 32 == 25)
            or (in_classes and index % 32 == 22)
            or (in_classes and index % 64 == 54)
        )
    if set_name == "res25_mod32":
        return in_classes and index % 32 == 25
    if set_name == "res22_mod32":
        return in_classes and index % 32 == 22
    if set_name == "res54_mod64":
        return in_classes and index % 64 == 54
    fail(f"unknown set {set_name}")


def build_subsequences() -> list[dict]:
    if not ORDER_REPORT.is_file():
        fail(f"missing order report: {ORDER_REPORT}")
    doc = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    payload = doc["payload"]
    selector = doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        fail(f"payload/selector lengths {len(payload)}/{len(selector)} != 256")
    if payload.count("Z") != 1:
        fail(f"payload contains {payload.count('Z')} Z letters, expected sole Z")
    z_index = payload.index("Z")
    objects = {
        "full256": list(range(256)),
        "after_Z": list(range(z_index + 1, 256)),
    }
    if len(objects["after_Z"]) != 211:
        fail(f"after_Z size {len(objects['after_Z'])} != 211")
    subsequences: list[dict] = []
    for object_name in ("full256", "after_Z"):
        for set_name in SET_NAMES:
            positions = [
                i for i in objects[object_name]
                if set_keeps(set_name, i, selector[i])
            ]
            text = "".join(payload[i] for i in positions)
            if not text:
                fail(f"empty subsequence {object_name}/{set_name}")
            subsequences.append({
                "subsequence_id": f"{object_name}/{set_name}",
                "object": object_name,
                "set": set_name,
                "length": len(text),
                "subsequence_sha256": sha256_hex(text.encode("ascii")),
                "_text": text,
            })
    if len(subsequences) != EXPECTED_COUNTS["subsequences"]:
        fail(f"built {len(subsequences)} subsequences, expected 8")
    return subsequences


def build_materials(subsequences: list[dict]) -> list[dict]:
    materials: list[dict] = []
    for sub in subsequences:
        ascii_bytes = sub["_text"].encode("ascii")
        a1z26 = "".join(str(ord(ch) - 64) for ch in sub["_text"])
        variants = [
            ("subseq_ascii", ascii_bytes),
            ("subseq_sha256hex_ascii",
             sha256_hex(ascii_bytes).encode("ascii")),
            ("a1z26_ascii", a1z26.encode("ascii")),
        ]
        for form_name, password in variants:
            materials.append({
                "material_id": f"{sub['subsequence_id']}/{form_name}",
                "subsequence_id": sub["subsequence_id"],
                "material_form": form_name,
                "length": len(password),
                "material_sha256": sha256_hex(password),
                "_password": password,
            })
    if len(materials) != EXPECTED_COUNTS["materials"]:
        fail(f"built {len(materials)} materials, expected 24")
    return materials


# --- blob set: the 6 distinct block-aligned Salted__ ciphertexts of the
#     C03 inventory (075 results/c03_blob_inventory_report.json,
#     decoded_entries), each re-derived and hash-pinned as in 075 C03/C04 ---


def b64decode_strict(text: str, label: str) -> bytes:
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        fail(f"{label}: base64 decode failed: {exc}")


def b64decode_padded(text: str) -> bytes:
    """Whitespace-stripped padded decode, as in 075 C03."""
    text = re.sub(r"\s+", "", text)
    return base64.b64decode(text + "=" * (-len(text) % 4))


# (blob_id, C03 decoded-entry id, size, sha256, salt_hex)
BLOB_PINS = {
    "phase2": ("decoded:phase2", 672,
               "a089144531c666e59770c799427c05d1ea4ae074857b97d61b8d3924ff14c7e7",
               "06286612d43ed7ed"),
    "phase3": ("decoded:phase3", 4112,
               "9163a38d8c49038d01005bc468d9c677183b49b14d7a88fdf3bade75d1443f30",
               "9fbc451d13d071f4"),
    "phase3.2": ("decoded:phase3.2", 2448,
                 "9d172dc017034564b40eb381fa61e31421f509a08430864c77ccf86cfc8fe784",
                 "eefc4c5befc1656a"),
    "cosmic": ("decoded:cosmic_ciphertext", 1344,
               "b18950551a4dd0cb8a9378f0906ba18c03a15f0ee83eb98c6bc90165c5f79805",
               "2d3f6fe06dc950e6"),
    "BLOB128": ("decoded:BLOB128_A+z+B", 96,
                "9e2831e1b34b5f34796df47ccaf6530d48d371c61a6bff84d60db1064fa7a258",
                "3ab585348552415d"),
    "p32_lock": ("decoded:p32_lock", 96,
                 "291dfd6f3e759ec2e272b35a00c24907da70c3e7a9291b4c13605c7b0b4f3de9",
                 "b45a5e3d827593ca"),
}


def build_blobs() -> list[dict]:
    blobs: list[dict] = []

    def add(blob_id, source, data):
        c03_id, size, sha, salt_hex = BLOB_PINS[blob_id]
        if len(data) != size:
            fail(f"{blob_id}: size {len(data)} != C03 pinned {size}")
        if sha256_hex(data) != sha:
            fail(f"{blob_id}: sha256 != C03 pinned value ({c03_id})")
        if data[:8] != b"Salted__":
            fail(f"{blob_id}: missing Salted__ header")
        if data[8:16].hex() != salt_hex:
            fail(f"{blob_id}: salt {data[8:16].hex()} != C03 pinned {salt_hex}")
        ct = data[16:]
        if not ct or len(ct) % 16 != 0:
            fail(f"{blob_id}: ciphertext not block-aligned")
        blobs.append({
            "blob_id": blob_id,
            "c03_entry": c03_id,
            "source": source,
            "size": len(data),
            "sha256": sha256_hex(data),
            "salt_hex": salt_hex,
            "ciphertext_size": len(ct),
            "_ct": ct,
            "_salt": data[8:16],
        })

    add("phase2",
        "experiments/005-crypto-controls/phase2.bin",
        (ROOT / "experiments" / "005-crypto-controls" / "phase2.bin")
        .read_bytes())
    add("phase3",
        "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase2-assets/"
        "phase3_aes.txt (base64-decoded)",
        b64decode_padded(
            (ROOT / "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/"
             "phase2-assets/phase3_aes.txt").read_text(encoding="utf-8")))
    add("phase3.2",
        "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase3-assets/"
        "phase3.2-aes.txt (base64-decoded)",
        b64decode_padded(
            (ROOT / "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/"
             "phase3-assets/phase3.2-aes.txt").read_text(encoding="utf-8")))
    add("cosmic",
        "derived/transcriptions/salphaseion/textarea_1.txt "
        "(base64-decoded)",
        b64decode_padded(
            (ROOT / "derived/transcriptions/salphaseion/textarea_1.txt")
            .read_text(encoding="utf-8")))

    # BLOB128 assembly, exactly as in 075 C04 (region raw strings).
    if not REGIONS.is_file():
        fail(f"missing region map: {REGIONS}")
    registry = json.loads(REGIONS.read_text(encoding="utf-8"))
    regions = {r["region_id"]: r for r in registry["meta"]["regions"]}
    frag_a = regions["R3B64A_63"]["raw"]
    z_blob = regions["ZBLOB958"]["raw"]
    frag_b = regions["R4B64B_64"]["raw"]
    if regions["BLOB128"]["raw"] != frag_a + z_blob + frag_b:
        fail("BLOB128 registry raw != R3B64A_63 + ZBLOB958 + R4B64B_64")
    add("BLOB128",
        "experiments/sal_final_search/sal_regions.json BLOB128 "
        "(base64-decoded)",
        b64decode_strict(frag_a + z_blob + frag_b, "BLOB128"))

    # p32 lock, exactly as in 075 C03: the Salted__ base64 line of
    # phase3.2.txt plus the following line (128 chars -> 96 bytes).
    p32_lines = (
        ROOT / "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/"
        "phase3-assets/phase3.2.txt"
    ).read_bytes().decode("utf-8", "replace").splitlines()
    start = next(i for i, ln in enumerate(p32_lines) if "U2FsdGVkX1" in ln)
    p32_b64 = p32_lines[start].strip() + p32_lines[start + 1].strip()
    if len(p32_b64) != 128:
        fail(f"p32 lock base64 length {len(p32_b64)} != 128 (C03)")
    add("p32_lock",
        "raw/github/Naddiseo-gsmgio-5btc-puzzle/working/phase3-assets/"
        "phase3.2.txt lines 11-12 (base64-decoded)",
        b64decode_padded(p32_b64))

    if len(blobs) != EXPECTED_COUNTS["blobs"]:
        fail(f"built {len(blobs)} blobs, expected 6")
    return blobs


# --- decryption attempts: established EVP forms only ---


def evp_decrypt(blob_ct: bytes, salt: bytes, password: bytes,
                digest: str) -> bytes:
    key, iv = evp_bytes_to_key(password, salt, digest=digest)
    return aes_cbc_decrypt(key, iv, blob_ct)


# --- controls ---


def run_controls(blobs: list[dict], materials: list[dict]) -> dict:
    controls: dict = {}
    by_id = {b["blob_id"]: b for b in blobs}
    phase2_blob = by_id["phase2"]

    # Control 1: known Phase-2 decrypt, password = sha256("causality")
    # hex string, EVP sha256 (Phase 2's established form).
    causality_password = (
        hashlib.sha256(b"causality").hexdigest().encode("ascii")
    )
    raw = evp_decrypt(phase2_blob["_ct"], phase2_blob["_salt"],
                      causality_password, "sha256")
    body = strict_unpad(raw)
    controls["phase2_known_decrypt"] = {
        "blob": "phase2",
        "digest": "sha256",
        "password_form": "sha256('causality') hex string (established, "
                         "Phase 2)",
        "padding_valid": body is not None,
        "plaintext_length": len(body) if body is not None else None,
        "plaintext_sha256": sha256_hex(body) if body is not None else None,
        "expected_length": PHASE2_PLAINTEXT_LENGTH,
        "expected_sha256": PHASE2_PLAINTEXT_SHA256,
        "pass": bool(
            body is not None
            and len(body) == PHASE2_PLAINTEXT_LENGTH
            and sha256_hex(body) == PHASE2_PLAINTEXT_SHA256
        ),
    }
    if not controls["phase2_known_decrypt"]["pass"]:
        fail("Phase 2 positive control FAILED; probe inconclusive")

    # Control 2: planted blob keyed by one of this batch's materials
    # under EVP sha256, decrypted back in-script.
    planted_material = next(
        m for m in materials
        if m["material_id"] == "full256/union/subseq_ascii"
    )
    key, iv = evp_bytes_to_key(planted_material["_password"],
                               PLANTED_SALT, digest="sha256")
    planted_ct = aes_cbc_encrypt(key, iv, pkcs7_pad(PLANTED_PLAINTEXT))
    recovered_raw = evp_decrypt(planted_ct, PLANTED_SALT,
                                planted_material["_password"], "sha256")
    recovered = strict_unpad(recovered_raw)
    gate = plaintext_gate(recovered) if recovered is not None else None
    controls["planted_union_material"] = {
        "material_id": planted_material["material_id"],
        "material_sha256": planted_material["material_sha256"],
        "digest": "sha256",
        "salt_hex": PLANTED_SALT.hex(),
        "plaintext_length": len(PLANTED_PLAINTEXT),
        "plaintext_sha256": sha256_hex(PLANTED_PLAINTEXT),
        "recovered_exact": recovered == PLANTED_PLAINTEXT,
        "plaintext_gate_pass": bool(gate and gate["gate_pass"]),
        "pass": bool(
            recovered == PLANTED_PLAINTEXT and gate and gate["gate_pass"]
        ),
    }
    if not controls["planted_union_material"]["pass"]:
        fail("planted union-material control FAILED; probe inconclusive")

    controls["all_pass"] = True
    return controls


# --- main ---


def main() -> int:
    subsequences = build_subsequences()
    materials = build_materials(subsequences)
    blobs = build_blobs()

    controls = run_controls(blobs, materials)

    records = []
    gate_passes = []
    padding_valid_count = 0
    for blob in blobs:
        for material in materials:
            for digest in DIGESTS:
                raw = evp_decrypt(blob["_ct"], blob["_salt"],
                                  material["_password"], digest)
                body = strict_unpad(raw)
                record = {
                    "blob": blob["blob_id"],
                    "material_id": material["material_id"],
                    "material_sha256": material["material_sha256"],
                    "digest": digest,
                    "padding_valid": body is not None,
                }
                if body is not None:
                    padding_valid_count += 1
                    gate = plaintext_gate(body)
                    record["plaintext_gate"] = gate
                    if gate["gate_pass"]:
                        gate_passes.append({
                            "blob": blob["blob_id"],
                            "material_id": material["material_id"],
                            "material_sha256": material["material_sha256"],
                            "digest": digest,
                            "plaintext_length": len(body),
                            "plaintext_sha256": sha256_hex(body),
                        })
                records.append(record)

    counts = {
        "subsequences": len(subsequences),
        "materials": len(materials),
        "blobs": len(blobs),
        "digests": len(DIGESTS),
        "attempts": len(records),
        "padding_valid": padding_valid_count,
        "plaintext_gate_passes": len(gate_passes),
        "oracle_checks": 0,
    }
    if counts["attempts"] != EXPECTED_COUNTS["attempts"]:
        fail(f"attempt count {counts['attempts']} != expected 288")

    report = {
        "experiment": "078-parity-residues-2026-11-30",
        "agent": "F07",
        "assignment": "union subsequence and deeper residue subsequences "
                      "as AES/password material against the 6 "
                      "block-aligned Salted__ blobs (C03 inventory), "
                      "established EVP forms only",
        "script": "experiments/078-parity-residues-2026-11-30/scripts/"
                  "f07_key_material.py",
        "forms": [
            "OpenSSL Salted__ EVP_BytesToKey md5 -> AES-256-CBC",
            "OpenSSL Salted__ EVP_BytesToKey sha256 -> AES-256-CBC",
        ],
        "subsequences": [
            {k: v for k, v in s.items() if not k.startswith("_")}
            for s in subsequences
        ],
        "materials": [
            {k: v for k, v in m.items() if not k.startswith("_")}
            for m in materials
        ],
        "blobs": [
            {k: v for k, v in b.items() if not k.startswith("_")}
            for b in blobs
        ],
        "controls": controls,
        "counts": counts,
        "plaintext_gate_passes": gate_passes,
        "attempts": records,
        "notes": "No oracle checks: decryption outputs are plaintext "
                 "candidates, not key material. Gate-passing plaintexts "
                 "are recorded above by sha256 and length only; CI / a "
                 "reviewer routes them. Materials and passwords are "
                 "recorded as hashes only.",
        "negative_criteria": "negative iff controls all pass, all 288 "
                             "attempts complete, and 0 plaintext gate "
                             "passes",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        "F07 key-material: attempts={attempts} padding_valid={padding} "
        "gate_passes={passes} oracle_checks=0 controls=PASS".format(
            attempts=counts["attempts"],
            padding=padding_valid_count,
            passes=len(gate_passes),
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
