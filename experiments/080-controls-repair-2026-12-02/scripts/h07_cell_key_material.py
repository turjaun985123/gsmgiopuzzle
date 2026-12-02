"""H07 (Batch 008 / Experiment 080): cell key material.

The CI-verified carrying cells of Batch 006 (F02/F03), re-read in
Batch 007 as G07's S1/S2/S3, plus their joint interleave S4, are
tested as AES password material against the 6 distinct block-aligned
Salted__ ciphertexts of the C03 inventory (075), using ONLY the
established OpenSSL EVP form -- the E07 (077) pattern, copied exactly
(blob pins, password forms, EVP forms, C04 gate, controls-first
discipline; this file does NOT import E07):

  OpenSSL Salted__ AES-256-CBC with EVP_BytesToKey, digest md5 or
  sha256 (the only two EVP digests established in-repo: Phase 2 used
  EVP sha256 with password = sha256("causality") hex string; Cosmic
  used EVP md5 -- see experiments/075-digitstream-blobs-2026-11-29/
  scripts/c04_digitstream_decrypt.py, whose machinery E07 copied and
  this file copies from E07).

Subsequences (EXACTLY 4, fixed). Construction copied from G07
(experiments/079-odd-row-stream-2026-11-30/scripts/
g07_cell_readings.py): payload and selector are taken from
experiments/072-prime-bit-selector-2026-10-14/order_report.json
("payload" + "selector"); indices are original payload indices,
never reset; row = original index // 16, column = original index
% 16, row parity = row % 2, class = the aligned selector symbol at
the original index; after_Z = the positions after the sole Z.
Sets are read in original-index order:

  S1  column 9 x odd rows, full256                    8 letters
  S2  selector class D x odd rows, after_Z            25 letters
  S3  selector class B x column 9 x odd rows, full256 3 letters
  S4  joint interleave of S1 and S2 (definition below)

S4 INTERLEAVE DEFINITION (pre-registered in agents/H07.md; the same
rule PROTOCOL H06 describes, 'S1 letters interleaved with S2
letters in row order', implemented as a position-order merge):
merge the two sets' (original-index, letter) pairs, sorted by
original index. The merge is over PAIRS, not over the position-set
union: a position belonging to both S1 and S2 contributes one pair
from each set (its letter twice, S1's pair first -- Python's sort
is stable and S1's pairs precede S2's in the merged list). S4's
length is therefore len(S1) + len(S2) = 33, regardless of overlap.

The S1/S2/S3 sizes are cross-checked in-script against the F02/F03
census reports (experiments/078-parity-residues-2026-11-30/results/
f02_column_parity_census_report.json and f03_class_parity_census_
report.json), exactly as G07 cross-checked them: the expected sizes
are TAKEN FROM those reports (F02 cell full256/col9/odd = 8; F03
cells after_Z/D/odd = 25, full256/B/col9/odd = 3) and asserted
against the in-script extraction; any mismatch aborts loudly.

Materials (3 forms per subsequence, 4 subsequences = 12 materials;
the E07 forms):
  (i)   the subsequence ASCII bytes as password;
  (ii)  sha256(subsequence) hex string, as ASCII password (the
        Phase 2 password form);
  (iii) the A1Z26 digit string of the subsequence (A=1..Z=26,
        decimal values concatenated with no separator or padding),
        as ASCII password.

Attempts: 12 materials x 6 blobs x 2 EVP digests (md5, sha256)
= 144. Per attempt the report records: blob id, material id (the
material itself is recorded as a hash only), digest, padding_valid
(strict PKCS#7), and -- when padding is valid -- the result of the
repo plaintext gate (the C04 gate, copied via E07). Gate passes are
counted; a gate-passing plaintext is recorded by sha256 and length
ONLY (never plaintext text).

NO oracle checks are performed (oracle_checks = 0): decryption
outputs are plaintext candidates, not key material (E07
discipline). If a gate-passing plaintext appears, the CI report
records its sha256/length and a reviewer routes it. hits is the
empty list: this probe has no prize-target comparison at all.

Controls (both must pass BEFORE candidate attempts are counted;
any failure aborts with exit 1 -- E07 discipline):
  1. Known Phase-2 decrypt: the phase2 blob with password
     sha256("causality") hex string + EVP sha256 must decrypt with
     valid padding to the known Phase-2 plaintext -- length 648 and
     sha256 e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a,
     as recorded in 075 C04's report and in the C03 inventory.
  2. Planted control: a known gate-passing plaintext is encrypted
     in-script under EVP sha256 with a batch material (S1, form
     (i)), then decrypted back; recovery must be byte-exact and
     the recovered text must pass the plaintext gate.

Report hygiene: hashes and counts only. No subsequence, material,
password, key, or decrypted output is written to the report or
printed (the subsequence strings ARE material form (i), so they
are recorded by length + sha256 only).

Deterministic, stdlib + the cryptography library only (as E07 uses
it for AES; cryptography is a declared pyproject.toml dependency,
>=42,<48). No EC usage, no oracle import, no network, no
timestamps. Run only in CI.
Writes experiments/080-controls-repair-2026-12-02/results/
h07_cell_key_material_report.json and prints a one-line summary.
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
OUT = EXP_DIR / "results" / "h07_cell_key_material_report.json"
ORDER_REPORT = (
    ROOT / "experiments" / "072-prime-bit-selector-2026-10-14"
    / "order_report.json"
)
F02_REPORT = (
    ROOT
    / "experiments/078-parity-residues-2026-11-30/results/"
      "f02_column_parity_census_report.json"
)
F03_REPORT = (
    ROOT
    / "experiments/078-parity-residues-2026-11-30/results/"
      "f03_class_parity_census_report.json"
)
REGIONS = ROOT / "experiments" / "sal_final_search" / "sal_regions.json"

DIGESTS = ("md5", "sha256")

EXPECTED_COUNTS = {
    "subsequences": 4,
    "materials": 12,
    "blobs": 6,
    "digests": 2,
    "attempts": 144,
}

EXPECTED_SIZES = {
    "S1": 8,
    "S2": 25,
    "S3": 3,
    "S4": 33,  # len(S1) + len(S2): pair merge, duplicates retained
}

# Known Phase-2 plaintext (see module docstring for sources).
PHASE2_PLAINTEXT_LENGTH = 648
PHASE2_PLAINTEXT_SHA256 = (
    "e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a"
)

PLANTED_SALT = b"H07PLANT"  # exactly 8 bytes, fixed for determinism
PLANTED_PLAINTEXT = (
    b"This is a planted control message for the digit stream decryption "
    b"probe, and it contains ordinary English words so that the "
    b"structured plaintext scoring gate can recognise sustained readable "
    b"text when the correct key is used to open the sealed message."
)

# A04 (073) plaintext scoring constants, copied verbatim from 075 C04
# (via E07).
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
    raise SystemExit(f"H07 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- established in-repo crypto forms (copied from E07, which copied
#     them from 075 C04; no new KDF is introduced) ---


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
    """071 endpoint_probe unpad rule, verbatim semantics (via 075 C04 / E07)."""
    if not raw:
        return None
    p = raw[-1]
    return raw[:-p] if 1 <= p <= 16 and raw[-p:] == bytes([p]) * p else None


# --- plaintext gate: 071 diagnostics + 073 A04 letter scoring,
#     copied verbatim from 075 C04 (via E07) ---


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


# --- cell subsequences: payload/selector from order_report.json,
#     set constructions copied from G07 (079) ---


def census_expected_sizes() -> dict:
    """Expected S1/S2/S3 sizes TAKEN FROM the F02/F03 census reports,
    exactly as G07 read them."""
    if not F02_REPORT.is_file():
        fail(f"missing F02 census report: {F02_REPORT}")
    if not F03_REPORT.is_file():
        fail(f"missing F03 census report: {F03_REPORT}")
    f02 = json.loads(F02_REPORT.read_text(encoding="utf-8"))
    f03 = json.loads(F03_REPORT.read_text(encoding="utf-8"))

    def f02_cell(obj: str, column: int, parity: str) -> int:
        for cell in f02["cells"]:
            if (
                cell["object"] == obj
                and cell["column"] == column
                and cell["row_parity"] == parity
            ):
                return int(cell["positions_in_object"])
        fail(f"F02 census lacks cell {obj}/col{column}/{parity}")

    def f03_cell(family: str, obj: str, cls: str, parity: str,
                 column: int | None = None) -> int:
        for cell in f03["cells"]:
            if (
                cell["family"] == family
                and cell["object"] == obj
                and cell["selector_class"] == cls
                and cell["row_parity"] == parity
                and (column is None or cell.get("column") == column)
            ):
                return int(cell["positions_in_object"])
        fail(f"F03 census lacks cell {family}/{obj}/{cls}/{parity}/col{column}")

    return {
        "S1_from_F02_full256_col9_odd": f02_cell("full256", 9, "odd"),
        "S2_from_F03_after_Z_classD_odd": f03_cell(
            "A_class_x_parity", "after_Z", "D", "odd"
        ),
        "S3_from_F03_full256_classB_col9_odd": f03_cell(
            "B_column_x_class_x_parity", "full256", "B", "odd", column=9
        ),
    }


def build_subsequences() -> tuple[list[dict], dict]:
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
    after_z = list(range(z_index + 1, 256))
    if len(after_z) != 211:
        fail(f"after_Z size {len(after_z)} != 211")

    def row_parity(i: int) -> int:
        return (i // 16) % 2

    # Set constructions copied from G07's extract().
    s1_positions = [
        i for i in range(256)
        if i % 16 == 9 and row_parity(i) == 1
    ]
    s2_positions = [
        i for i in after_z
        if selector[i] == "D" and row_parity(i) == 1
    ]
    s3_positions = [
        i for i in range(256)
        if selector[i] == "B" and i % 16 == 9 and row_parity(i) == 1
    ]

    # S4: joint interleave of S1 and S2 -- position-order merge of
    # the two sets' (original-index, letter) pairs (see module
    # docstring). Pairs, not the position union: an index in both
    # sets contributes its letter twice, S1's pair first (stable
    # sort over S1 pairs followed by S2 pairs).
    s4_pairs = sorted(
        [(i, payload[i]) for i in s1_positions]
        + [(i, payload[i]) for i in s2_positions],
        key=lambda pair: pair[0],
    )
    s4_positions = [i for i, _ch in s4_pairs]
    s4_text = "".join(ch for _i, ch in s4_pairs)

    definitions = {
        "S1": ("column 9 x odd rows, full256", s1_positions),
        "S2": ("selector class D x odd rows, after_Z", s2_positions),
        "S3": ("selector class B x column 9 x odd rows, full256",
               s3_positions),
        "S4": ("joint interleave of S1 and S2: (original-index, "
               "letter) pairs of S1 and S2 merged sorted by original "
               "index (position-order merge; pair merge, duplicates "
               "retained)", s4_positions),
    }
    subsequences: list[dict] = []
    for name in ("S1", "S2", "S3", "S4"):
        definition, positions = definitions[name]
        text = s4_text if name == "S4" else "".join(
            payload[i] for i in positions
        )
        if not text:
            fail(f"empty subsequence {name}")
        if len(text) != EXPECTED_SIZES[name]:
            fail(
                f"{name} size {len(text)} != declared "
                f"{EXPECTED_SIZES[name]}"
            )
        subsequences.append({
            "subsequence_id": name,
            "definition": definition,
            "length": len(text),
            "positions_count": len(positions),
            "subsequence_sha256": sha256_hex(text.encode("ascii")),
            "_text": text,
        })
    if len(subsequences) != EXPECTED_COUNTS["subsequences"]:
        fail(f"built {len(subsequences)} subsequences, expected 4")

    # Census cross-check (G07 pattern): expected sizes are read from
    # the F02/F03 reports themselves and asserted against the
    # extraction; a mismatch invalidates the extraction, so fail
    # immediately.
    expected = census_expected_sizes()
    checks = {
        "census_S1_matches_declared": bool(
            expected["S1_from_F02_full256_col9_odd"] == EXPECTED_SIZES["S1"]
        ),
        "census_S2_matches_declared": bool(
            expected["S2_from_F03_after_Z_classD_odd"] == EXPECTED_SIZES["S2"]
        ),
        "census_S3_matches_declared": bool(
            expected["S3_from_F03_full256_classB_col9_odd"]
            == EXPECTED_SIZES["S3"]
        ),
        "extracted_S1_matches_census": bool(
            len(subsequences[0]["_text"])
            == expected["S1_from_F02_full256_col9_odd"]
        ),
        "extracted_S2_matches_census": bool(
            len(subsequences[1]["_text"])
            == expected["S2_from_F03_after_Z_classD_odd"]
        ),
        "extracted_S3_matches_census": bool(
            len(subsequences[2]["_text"])
            == expected["S3_from_F03_full256_classB_col9_odd"]
        ),
        "S4_length_is_S1_plus_S2": bool(
            len(subsequences[3]["_text"])
            == len(subsequences[0]["_text"]) + len(subsequences[1]["_text"])
        ),
    }
    if not all(checks.values()):
        fail(f"extraction census cross-check failed: {checks}")
    cross_check = {
        "census_expected_sizes": expected,
        "checks": checks,
        "sources": [
            "experiments/078-parity-residues-2026-11-30/results/"
            "f02_column_parity_census_report.json",
            "experiments/078-parity-residues-2026-11-30/results/"
            "f03_class_parity_census_report.json",
        ],
        "pass": True,
    }
    return subsequences, cross_check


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
        fail(f"built {len(materials)} materials, expected 12")
    return materials


# --- blob set: the 6 distinct block-aligned Salted__ ciphertexts of
#     the C03 inventory (075 results/c03_blob_inventory_report.json,
#     decoded_entries), each re-derived and hash-pinned exactly as
#     in E07 (which followed 075 C03/C04) ---


def b64decode_strict(text: str, label: str) -> bytes:
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        fail(f"{label}: base64 decode failed: {exc}")


def b64decode_padded(text: str) -> bytes:
    """Whitespace-stripped padded decode, as in 075 C03."""
    text = re.sub(r"\s+", "", text)
    return base64.b64decode(text + "=" * (-len(text) % 4))


# (blob_id, C03 decoded-entry id, size, sha256, salt_hex) -- copied
# exactly from E07's BLOB_PINS.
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

    # BLOB128 assembly, exactly as in E07 / 075 C04 (region raw strings).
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

    # p32 lock, exactly as in E07 / 075 C03: the Salted__ base64 line
    # of phase3.2.txt plus the following line (128 chars -> 96 bytes).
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


# --- controls (run FIRST, before any candidate attempt is counted;
#     any failure aborts with exit 1 -- E07 discipline) ---


def run_controls(blobs: list[dict], materials: list[dict],
                 cross_check: dict) -> dict:
    controls: dict = {}
    by_id = {b["blob_id"]: b for b in blobs}
    phase2_blob = by_id["phase2"]

    # Extraction census cross-check (asserted during construction;
    # recorded here as a control entry).
    controls["extraction_census_cross_check"] = cross_check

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

    # Control 2: planted blob keyed by a batch cell material (S1,
    # form (i)) under EVP sha256, decrypted back in-script;
    # recovery must be byte-exact and pass the plaintext gate.
    planted_material = next(
        m for m in materials
        if m["material_id"] == "S1/subseq_ascii"
    )
    key, iv = evp_bytes_to_key(planted_material["_password"],
                               PLANTED_SALT, digest="sha256")
    planted_ct = aes_cbc_encrypt(key, iv, pkcs7_pad(PLANTED_PLAINTEXT))
    recovered_raw = evp_decrypt(planted_ct, PLANTED_SALT,
                                planted_material["_password"], "sha256")
    recovered = strict_unpad(recovered_raw)
    gate = plaintext_gate(recovered) if recovered is not None else None
    controls["planted_batch_material"] = {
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
    if not controls["planted_batch_material"]["pass"]:
        fail("planted batch-material control FAILED; probe inconclusive")

    controls["all_pass"] = True
    return controls


# --- main ---


def main() -> int:
    subsequences, cross_check = build_subsequences()
    materials = build_materials(subsequences)
    blobs = build_blobs()

    # Controls run FIRST; run_controls aborts with exit 1 on any
    # failure, before a single candidate attempt is counted.
    controls = run_controls(blobs, materials, cross_check)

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
                        # Gate passes are recorded by plaintext
                        # sha256 + length ONLY (plus the attempt's
                        # own identifiers); never plaintext text.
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
        "attempts": EXPECTED_COUNTS["attempts"],
        "attempts_executed": len(records),
        "padding_valid": padding_valid_count,
        "plaintext_gate_passes": len(gate_passes),
        "oracle_checks": 0,
    }
    if counts["attempts"] != 144:
        fail(f"declared attempts {counts['attempts']} != 144")
    if counts["attempts_executed"] != EXPECTED_COUNTS["attempts"]:
        fail(
            f"attempt count {counts['attempts_executed']} != expected 144"
        )

    report = {
        "experiment": "080-controls-repair-2026-12-02",
        "agent": "H07",
        "assignment": "cell subsequences S1/S2/S3 + joint interleave "
                      "S4 as AES/password material against the 6 "
                      "block-aligned Salted__ blobs (C03 inventory), "
                      "established EVP forms only (E07 pattern)",
        "script": "experiments/080-controls-repair-2026-12-02/scripts/"
                  "h07_cell_key_material.py",
        "forms": [
            "OpenSSL Salted__ EVP_BytesToKey md5 -> AES-256-CBC",
            "OpenSSL Salted__ EVP_BytesToKey sha256 -> AES-256-CBC",
        ],
        "interleave_definition": (
            "S4 = joint interleave of S1 and S2, implemented as a "
            "position-order merge: the two sets' (original-index, "
            "letter) pairs merged sorted by original index. Pair "
            "merge, not position-set union: an index in both sets "
            "contributes its letter twice (S1's pair first, stable "
            "sort); len(S4) = len(S1) + len(S2) = 33."
        ),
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
        "hits": [],
        "notes": "No oracle checks: decryption outputs are plaintext "
                 "candidates, not key material. Gate-passing "
                 "plaintexts are recorded above by sha256 and length "
                 "only; CI / a reviewer routes them. Materials and "
                 "passwords are recorded as hashes only.",
        "negative_criteria": "negative iff controls all pass, all "
                             "144 attempts complete, and 0 plaintext "
                             "gate passes",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        "H07 cell-key-material: attempts={attempts} "
        "padding_valid={padding} gate_passes={passes} "
        "oracle_checks=0 controls=PASS".format(
            attempts=counts["attempts_executed"],
            padding=padding_valid_count,
            passes=len(gate_passes),
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
