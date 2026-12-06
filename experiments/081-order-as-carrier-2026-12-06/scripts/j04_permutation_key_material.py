"""J04 (Batch 009 / Experiment 081): permutation key material.

The within-class sorting permutation of the canonical payload objects
(full256 and after_Z, as defined in agents/J04.md) is read as key
material: three byte objects (permutation bytes, Lehmer bytes, rank
bytes) per object, in both directions, are tested as AES passwords
against the 6 distinct block-aligned Salted__ ciphertexts of the C03
inventory (075), using ONLY the established OpenSSL EVP form:

  OpenSSL Salted__ AES-256-CBC with EVP_BytesToKey, digest md5 or
  sha256 (the only two EVP digests established in-repo: Phase 2 used
  EVP sha256 with password = sha256("causality") hex string; Cosmic
  used EVP md5 -- see experiments/075-digitstream-blobs-2026-11-29/
  scripts/c04_digitstream_decrypt.py, whose machinery this file
  copies via experiments/077-restricted-decoder-2026-11-30/scripts/
  e07_key_material.py).

Canonical objects (binding, agents/J04.md):
  payload = 256 letters (23-letter alphabet; value = index in sorted
  alphabet), aligned selector B/C/D/E, from D02's construction
  (experiments/076-order-signal-2026-11-29/scripts/
  d02_order_statistics.py). full256 = all 256 positions. after_Z =
  211 positions with source_pair >= 49, original order/indices
  retained.
  Per class c: within-class letters L_1..L_m; order_c = indices sorted
  by (letter value, index) (stable) -- the indices are the original
  payload indices of the class's positions. Lehmer[k] = #{unused
  indices < order_c[k]}. Rank of a position = its rank in its class's
  stable sorted order (0-based).
  Byte objects: (a) permutation bytes = per class in B,C,D,E order,
  the order_c index values as raw bytes (value mod 256), concatenated;
  (b) Lehmer bytes = Lehmer digit values as raw bytes, classes
  concatenated B,C,D,E; (c) rank bytes = rank stream in payload order,
  values as raw bytes. Per object (full256, after_Z). "Direction" =
  the byte string as built (forward) or byte-reversed (reverse).

Materials: 3 byte objects x 2 objects x 2 directions = 12 byte
strings. Password forms per material (3, E07-style):
  (1) raw_bytes        -- the raw bytes as the password;
  (2) sha256_hex_ascii -- sha256(material) hex string (ascii) as the
                          password;
  (3) sha256_raw       -- the raw sha256(material) digest bytes as
                          the password.

Attempts: 12 materials x 3 forms x 6 C03 blobs x 2 EVP digests
(md5, sha256) = EXACTLY 432. Per attempt the report records: material
id, form, blob id, EVP digest, padding_valid, gate_pass; gate passes
are recorded by plaintext sha256 + length ONLY (E07 pattern).

NO oracle checks and NO address derivation at all: decryption outputs
are plaintext candidates, not key material (E07 discipline:
oracle_checks = 0). No EC math anywhere in this file.

Controls (all must pass before candidate attempts are counted; any
failure aborts with exit 1, E07 pattern):
  1. Blob pins verified (size/sha256/salt per C03 inventory).
  2. Phase2/causality known decrypt exact: the phase2 blob with
     password sha256("causality") hex string + EVP sha256 must
     decrypt to the known Phase-2 plaintext -- length 648 and sha256
     e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a
     (075 C04 report; C03 inventory).
  3. Planted round-trip: a known gate-passing plaintext is encrypted
     in-script under EVP sha256 with one of this probe's materials
     (permutation/full256/forward, form raw_bytes) and a fixed salt,
     then decrypted back; recovery must be byte-exact and pass the
     plaintext gate.

Report hygiene: hashes and counts only. No material, password, key,
or decrypted output is written to the report or printed (materials
are recorded by length + sha256 only). No fitted offsets.

Deterministic, stdlib + the cryptography library only (cryptography
is a declared pyproject.toml dependency, >=42,<48, and is the route
075 C04 / 077 E07 use for AES). No scipy, no base58, no coincurve.
No network, no timestamps. Run only in CI.
Writes experiments/081-order-as-carrier-2026-12-06/results/
j04_permutation_key_material_report.json and prints exactly one
summary line.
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
OUT = EXP_DIR / "results" / "j04_permutation_key_material_report.json"
ORDER_REPORT = (
    ROOT / "experiments" / "072-prime-bit-selector-2026-10-14"
    / "order_report.json"
)
PRIMARY_PAGE = ROOT / "raw" / "web" / "live" / "salphaseion" / "response.bin"
REGIONS = ROOT / "experiments" / "sal_final_search" / "sal_regions.json"

DIGESTS = ("md5", "sha256")
BYTE_OBJECTS = ("permutation", "lehmer", "rank")
OBJECT_NAMES = ("full256", "after_Z")
DIRECTIONS = ("forward", "reverse")
FORMS = ("raw_bytes", "sha256_hex_ascii", "sha256_raw")
CLASSES = ("B", "C", "D", "E")

EXPECTED_COUNTS = {
    "byte_objects": 3,
    "objects": 2,
    "directions": 2,
    "materials": 12,
    "forms_per_material": 3,
    "password_variants": 36,
    "blobs": 6,
    "digests": 2,
    "attempts": 432,
    "oracle_checks": 0,
}

# Known Phase-2 plaintext (see module docstring for sources).
PHASE2_PLAINTEXT_LENGTH = 648
PHASE2_PLAINTEXT_SHA256 = (
    "e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a"
)

PLANTED_SALT = b"J04PLANT"  # exactly 8 bytes, fixed for determinism
PLANTED_PLAINTEXT = (
    b"This is a planted control message for the digit stream decryption "
    b"probe, and it contains ordinary English words so that the "
    b"structured plaintext scoring gate can recognise sustained readable "
    b"text when the correct key is used to open the sealed message."
)

# A04 (073) plaintext scoring constants, copied verbatim from 075 C04
# via 077 E07.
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
    raise SystemExit(f"J04 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- established in-repo crypto forms (copied from 077 E07, which
#     copied them from 075 C04, which copied them from
#     scripts/crypto_vectors.py and scripts/reproduce_public_claims.py;
#     no new KDF is introduced) ---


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
    """071 endpoint_probe unpad rule, verbatim semantics (via 075 C04
    and 077 E07)."""
    if not raw:
        return None
    p = raw[-1]
    return raw[:-p] if 1 <= p <= 16 and raw[-p:] == bytes([p]) * p else None


# --- plaintext gate: 071 diagnostics + 073 A04 letter scoring,
#     copied verbatim from 075 C04 via 077 E07 ---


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
        is_json = False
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


# --- payload/selector construction: copied from 076 D02
#     (build_inputs, with square/decode copied there verbatim from
#     experiments/069-prime-balance-2026-10-13/bifid_audit.py and the
#     inputs() construction of experiments/070-binary-partitions-
#     2026-10-13/probe.py, re-expressed stdlib-only; attribution per
#     the J04 assignment) ---

BIFID_ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"


def square(key: str) -> str:
    return key + "".join(c for c in BIFID_ALPHABET if c not in key)


def decode(text: str, sq: str) -> str:
    # Independent expression of the whole-period coordinate split: put the
    # source's successive row/column coordinates in one vector and bisect it.
    coordinates = [v for c in text for v in divmod(sq.index(c), 5)]
    n = len(text)
    return "".join(sq[5 * r + c] for r, c in zip(coordinates[:n], coordinates[n:]))


def build_inputs() -> dict:
    page = PRIMARY_PAGE.read_bytes()
    ta = re.findall(rb"<textarea[^>]*>(.*?)</textarea>", page, re.S)[0]
    compact = b"".join(ta.split()).decode("ascii")
    lead, tail = compact[:91].upper(), compact[195:765].upper()
    key = "".join(dict.fromkeys(lead))
    sq = square(key)
    decoded = decode(tail, sq)
    if not decoded.startswith("BTCSEED"):
        fail("D02 construction: decoded text does not start with BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    if len(payload) != 256 or len(set(payload)) != 23:
        fail("D02 construction: payload is not 256 letters / 23-letter alphabet")
    if len(selector) != 256 or set(selector) - set("BCDE"):
        fail("D02 construction: selector is not 256 aligned B/C/D/E symbols")
    if len(keep) != 256:
        fail("D02 construction: keep list length != 256")
    return {"payload": payload, "selector": selector, "keep": keep}


def build_objects() -> dict:
    """Rebuild the canonical objects and cross-check them against
    order_report.json exactly as 076 D02 did."""
    if not ORDER_REPORT.is_file():
        fail(f"missing order report: {ORDER_REPORT}")
    doc = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    built = build_inputs()
    if built["payload"] != doc["payload"] or built["selector"] != doc["selector"]:
        fail("rebuilt payload/selector differ from order_report.json")
    payload = built["payload"]
    selector = built["selector"]
    source_pairs = built["keep"]
    objects = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if source_pairs[i] >= 49],
    }
    if len(objects["after_Z"]) != 211:
        fail(f"after_Z size {len(objects['after_Z'])} != 211")
    return {
        "payload": payload,
        "selector": selector,
        "source_pairs": source_pairs,
        "objects": objects,
        "construction_matches_order_report": True,
    }


# --- byte objects: permutation bytes, Lehmer bytes, rank bytes,
#     exactly as defined in agents/J04.md ---


def build_byte_strings(canonical: dict) -> list[dict]:
    payload = canonical["payload"]
    selector = canonical["selector"]
    alphabet = "".join(sorted(set(payload)))
    value_of = {ch: idx for idx, ch in enumerate(alphabet)}

    base_strings = []  # (byte_object, object_name, forward bytes)
    for object_name in OBJECT_NAMES:
        positions = canonical["objects"][object_name]
        permutation_parts = []
        lehmer_parts = []
        rank_of = {}
        for class_name in CLASSES:
            class_positions = [i for i in positions if selector[i] == class_name]
            # order_c: original indices sorted by (letter value, index).
            order_c = sorted(
                class_positions,
                key=lambda i: (value_of[payload[i]], i),
            )
            if sorted(order_c) != class_positions:
                fail(f"{object_name}/{class_name}: order_c is not a "
                     "permutation of the class positions")
            # Lehmer code over the unused sorted index list.
            unused = list(class_positions)  # increasing original order
            lehmer = []
            for chosen in order_c:
                digit = unused.index(chosen)
                lehmer.append(digit)
                unused.pop(digit)
            if any(digit >= len(class_positions) for digit in lehmer):
                fail(f"{object_name}/{class_name}: Lehmer digit out of range")
            for rank, original_index in enumerate(order_c):
                rank_of[original_index] = rank
            permutation_parts.extend(idx % 256 for idx in order_c)
            lehmer_parts.extend(lehmer)
        rank_stream = [rank_of[i] for i in positions]
        built = {
            "permutation": bytes(permutation_parts),
            "lehmer": bytes(lehmer_parts),
            "rank": bytes(rank_stream),
        }
        for byte_object in BYTE_OBJECTS:
            data = built[byte_object]
            if len(data) != len(positions):
                fail(f"{byte_object}/{object_name}: length {len(data)} "
                     f"!= object size {len(positions)}")
            base_strings.append({
                "byte_object": byte_object,
                "object": object_name,
                "object_size": len(positions),
                "_forward": data,
            })

    materials = []
    for base in base_strings:
        for direction in DIRECTIONS:
            data = base["_forward"] if direction == "forward" else base["_forward"][::-1]
            materials.append({
                "material_id": f"{base['byte_object']}/{base['object']}/{direction}",
                "byte_object": base["byte_object"],
                "object": base["object"],
                "direction": direction,
                "length": len(data),
                "material_sha256": sha256_hex(data),
                "_bytes": data,
            })
    if len(materials) != EXPECTED_COUNTS["materials"]:
        fail(f"built {len(materials)} materials, expected 12")
    return materials


def password_for(material: dict, form: str) -> bytes:
    raw = material["_bytes"]
    if form == "raw_bytes":
        return raw
    if form == "sha256_hex_ascii":
        return sha256_hex(raw).encode("ascii")
    if form == "sha256_raw":
        return hashlib.sha256(raw).digest()
    fail(f"unknown form {form}")
    return b""  # unreachable; fail() raises


# --- blob set: the 6 distinct block-aligned Salted__ ciphertexts of
#     the C03 inventory (075 results/c03_blob_inventory_report.json,
#     decoded_entries), each re-derived and hash-pinned as in 077 E07 ---


def b64decode_strict(text: str, label: str) -> bytes:
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        fail(f"{label}: base64 decode failed: {exc}")
        return b""  # unreachable; fail() raises


def b64decode_padded(text: str) -> bytes:
    """Whitespace-stripped padded decode, as in 075 C03 / 077 E07."""
    text = re.sub(r"\s+", "", text)
    return base64.b64decode(text + "=" * (-len(text) % 4))


# (blob_id, C03 decoded-entry id, size, sha256, salt_hex) -- copied
# exactly from 077 E07.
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

    # BLOB128 assembly, exactly as in 075 C04 / 077 E07 (region raw
    # strings).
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

    # p32 lock, exactly as in 075 C03 / 077 E07: the Salted__ base64
    # line of phase3.2.txt plus the following line (128 chars ->
    # 96 bytes).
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


# --- decryption attempts: established EVP forms only (077 E07) ---


def evp_decrypt(blob_ct: bytes, salt: bytes, password: bytes,
                digest: str) -> bytes:
    key, iv = evp_bytes_to_key(password, salt, digest=digest)
    return aes_cbc_decrypt(key, iv, blob_ct)


def evp_encrypt(salt: bytes, password: bytes, digest: str,
                padded_plaintext: bytes) -> bytes:
    key, iv = evp_bytes_to_key(password, salt, digest=digest)
    return aes_cbc_encrypt(key, iv, padded_plaintext)


# --- controls (run FIRST; any failure aborts with exit 1) ---


def run_controls(canonical: dict, blobs: list[dict],
                 materials: list[dict]) -> dict:
    controls: dict = {}

    # Control 0 (construction integrity): payload/selector rebuilt
    # exactly as D02 and matched against order_report.json; byte
    # object lengths already asserted during construction.
    controls["payload_construction"] = {
        "matches_order_report": bool(
            canonical["construction_matches_order_report"]
        ),
        "full256_size": len(canonical["objects"]["full256"]),
        "after_Z_size": len(canonical["objects"]["after_Z"]),
        "passed": bool(canonical["construction_matches_order_report"]),
    }
    if not controls["payload_construction"]["passed"]:
        fail("payload construction control FAILED; probe inconclusive")

    # Control 1: blob pins verified (size/sha256/salt per C03
    # inventory) -- enforced in build_blobs, which aborts on any
    # mismatch before this point is reached.
    controls["blob_pins"] = {
        "blobs_verified": len(blobs),
        "pin_fields": ["size", "sha256", "salt_hex"],
        "source": "C03 inventory decoded_entries, via 077 E07 BLOB_PINS",
        "passed": len(blobs) == EXPECTED_COUNTS["blobs"],
    }
    if not controls["blob_pins"]["passed"]:
        fail("blob pin control FAILED; probe inconclusive")

    # Control 2: known Phase-2 decrypt, password = sha256("causality")
    # hex string, EVP sha256 (Phase 2's established form), asserted
    # exact against the known plaintext length + sha256.
    by_id = {b["blob_id"]: b for b in blobs}
    phase2_blob = by_id["phase2"]
    causality_password = (
        hashlib.sha256(b"causality").hexdigest().encode("ascii")
    )
    raw = evp_decrypt(phase2_blob["_ct"], phase2_blob["_salt"],
                      causality_password, "sha256")
    body = strict_unpad(raw)
    controls["phase2_known_decrypt"] = {
        "blob_id": "phase2",
        "digest": "sha256",
        "password_form": "sha256('causality') hex string (established, "
                         "Phase 2)",
        "padding_valid": body is not None,
        "plaintext_length": len(body) if body is not None else None,
        "plaintext_sha256": sha256_hex(body) if body is not None else None,
        "expected_length": PHASE2_PLAINTEXT_LENGTH,
        "expected_sha256": PHASE2_PLAINTEXT_SHA256,
        "passed": bool(
            body is not None
            and len(body) == PHASE2_PLAINTEXT_LENGTH
            and sha256_hex(body) == PHASE2_PLAINTEXT_SHA256
        ),
    }
    if not controls["phase2_known_decrypt"]["passed"]:
        fail("Phase 2 positive control FAILED; probe inconclusive")

    # Control 3: planted round-trip -- a known gate-passing plaintext
    # encrypted in-script under EVP sha256 with one of this probe's
    # materials (permutation/full256/forward, form raw_bytes), then
    # decrypted back; recovery must be byte-exact and gate-passing.
    planted_material = next(
        m for m in materials
        if m["material_id"] == "permutation/full256/forward"
    )
    planted_password = password_for(planted_material, "raw_bytes")
    planted_ct = evp_encrypt(PLANTED_SALT, planted_password, "sha256",
                             pkcs7_pad(PLANTED_PLAINTEXT))
    recovered_raw = evp_decrypt(planted_ct, PLANTED_SALT,
                                planted_password, "sha256")
    recovered = strict_unpad(recovered_raw)
    gate = plaintext_gate(recovered) if recovered is not None else None
    controls["planted_round_trip"] = {
        "material_id": planted_material["material_id"],
        "material_sha256": planted_material["material_sha256"],
        "form": "raw_bytes",
        "digest": "sha256",
        "salt_hex": PLANTED_SALT.hex(),
        "plaintext_length": len(PLANTED_PLAINTEXT),
        "plaintext_sha256": sha256_hex(PLANTED_PLAINTEXT),
        "recovered_exact": recovered == PLANTED_PLAINTEXT,
        "plaintext_gate_pass": bool(gate and gate["gate_pass"]),
        "passed": bool(
            recovered == PLANTED_PLAINTEXT and gate and gate["gate_pass"]
        ),
    }
    if not controls["planted_round_trip"]["passed"]:
        fail("planted round-trip control FAILED; probe inconclusive")

    controls["all_pass"] = bool(
        controls["payload_construction"]["passed"]
        and controls["blob_pins"]["passed"]
        and controls["phase2_known_decrypt"]["passed"]
        and controls["planted_round_trip"]["passed"]
    )
    if not controls["all_pass"]:
        fail("controls FAILED; probe inconclusive")
    return controls


# --- main ---


def main() -> int:
    canonical = build_objects()
    materials = build_byte_strings(canonical)
    blobs = build_blobs()

    controls = run_controls(canonical, blobs, materials)

    records = []
    gate_passes = []
    padding_valid_count = 0
    for blob in blobs:
        for material in materials:
            for form in FORMS:
                password = password_for(material, form)
                for digest in DIGESTS:
                    raw = evp_decrypt(blob["_ct"], blob["_salt"],
                                      password, digest)
                    body = strict_unpad(raw)
                    gate_pass = False
                    if body is not None:
                        padding_valid_count += 1
                        gate = plaintext_gate(body)
                        gate_pass = bool(gate["gate_pass"])
                        if gate_pass:
                            gate_passes.append({
                                "material_id": material["material_id"],
                                "material_sha256": material["material_sha256"],
                                "form": form,
                                "blob_id": blob["blob_id"],
                                "digest": digest,
                                "plaintext_length": len(body),
                                "plaintext_sha256": sha256_hex(body),
                            })
                    records.append({
                        "material_id": material["material_id"],
                        "material_sha256": material["material_sha256"],
                        "form": form,
                        "blob_id": blob["blob_id"],
                        "digest": digest,
                        "padding_valid": body is not None,
                        "gate_pass": gate_pass,
                    })

    executed_counts = {
        "byte_objects": len(BYTE_OBJECTS),
        "objects": len(OBJECT_NAMES),
        "directions": len(DIRECTIONS),
        "materials": len(materials),
        "forms_per_material": len(FORMS),
        "password_variants": len(materials) * len(FORMS),
        "blobs": len(blobs),
        "digests": len(DIGESTS),
        "attempts": len(records),
        "padding_valid": padding_valid_count,
        "plaintext_gate_passes": len(gate_passes),
        "oracle_checks": 0,
    }
    for key, expected in EXPECTED_COUNTS.items():
        if executed_counts[key] != expected:
            fail(f"count mismatch: {key} {executed_counts[key]} != {expected}")

    counts = dict(executed_counts)

    summary = (
        "J04 permutation-key-material: attempts={} padding_valid={} "
        "gate_passes={} oracle_checks=0 controls=PASS"
    ).format(counts["attempts"], padding_valid_count, len(gate_passes))

    report = {
        "experiment": "081-order-as-carrier-2026-12-06",
        "agent": "J04",
        "assignment": "permutation bytes, Lehmer bytes and rank bytes "
                      "(full256 and after_Z, both directions) as AES "
                      "password material against the 6 C03 blobs, "
                      "established EVP forms only",
        "script": "experiments/081-order-as-carrier-2026-12-06/scripts/"
                  "j04_permutation_key_material.py",
        "summary": summary,
        "canonical_objects": (
            "payload = 256 letters (23-letter alphabet; value = index "
            "in sorted alphabet), aligned selector B/C/D/E, from "
            "D02's construction; full256 = all 256 positions; "
            "after_Z = 211 positions with source_pair >= 49, original "
            "order/indices retained; per class c, order_c = original "
            "indices sorted by (letter value, index) (stable); "
            "Lehmer[k] = #{unused indices < order_c[k]}; rank of a "
            "position = its rank in its class's stable sorted order "
            "(0-based)"
        ),
        "byte_objects": {
            "permutation": "per class in B,C,D,E order, the order_c "
                           "index values as raw bytes (value mod 256), "
                           "concatenated",
            "lehmer": "Lehmer digit values as raw bytes, classes "
                      "concatenated B,C,D,E",
            "rank": "rank stream in payload order, values as raw bytes",
            "direction": "the byte string as built (forward) or "
                         "byte-reversed (reverse)",
        },
        "forms": [
            "raw_bytes: the raw bytes as the password",
            "sha256_hex_ascii: sha256(material) hex string (ascii) as "
            "the password",
            "sha256_raw: the raw sha256(material) digest bytes as the "
            "password",
        ],
        "evp_forms": [
            "OpenSSL Salted__ EVP_BytesToKey md5 -> AES-256-CBC",
            "OpenSSL Salted__ EVP_BytesToKey sha256 -> AES-256-CBC",
        ],
        "declared_counts": dict(EXPECTED_COUNTS),
        "executed_counts": executed_counts,
        "counts": counts,
        "controls": controls,
        "materials": [
            {k: v for k, v in m.items() if not k.startswith("_")}
            for m in materials
        ],
        "blobs": [
            {k: v for k, v in b.items() if not k.startswith("_")}
            for b in blobs
        ],
        "plaintext_gate_passes": gate_passes,
        "hits": [],
        "attempts": records,
        "notes": "No oracle checks and no address derivation: "
                 "decryption outputs are plaintext candidates, not "
                 "key material (E07 discipline). Gate-passing "
                 "plaintexts are recorded above by sha256 and length "
                 "only; CI / a reviewer routes them. Materials and "
                 "passwords are recorded as hashes only. No fitted "
                 "offsets.",
        "negative_criteria": "negative iff controls all pass, all 432 "
                             "attempts complete, and 0 plaintext gate "
                             "passes",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
