"""J01 (Batch 009 / Experiment 081): sorting-permutation anatomy.

For each object (full256, after_Z), per selector class c in
{B, C, D, E}: the within-class stable ascending sorting permutation
order_c, its Lehmer code (factorial number system), the Lehmer
integer, the inverse permutation P_c (rank of each within-class
index in the sorted order), its parity and its cycle structure.
The object's Lehmer stream (per-class digits concatenated in class
order B, C, D, E) is then:

  * read as text, forward and reversed, digits mod 23 -> payload
    alphabet letters and digits mod 26 -> A..Z letters, and every
    stream word-scored with the A09-pattern scorer copied from 077
    E02 (streams are 256 / 211 chars, hence gate-grade >= 128);
  * used as key material (E07 forms) against the 6 C03 blobs:
    2 byte materials (Lehmer digit bytes; Lehmer integer bytes)
    x 2 objects x 2 directions x 3 forms x 6 blobs x 2 EVP digests
    (md5, sha256) = exactly 288 attempts;
  * checked through the verified oracle (074 oracle_verified.py,
    imported by file path; the ONLY derivation path): the same 8
    byte materials are evaluated, and any valid 32-byte scalar is
    passed to addresses_from_material and compared, both
    serializations, against both prize targets.

Canonical objects (binding, pre-registered in agents/J01.md):
payload = 256 letters (23-letter alphabet; value = index in sorted
alphabet), aligned selector B/C/D/E per position, from D02's
construction (076). full256 = all 256 positions. after_Z = the 211
positions with source_pair (keep index) >= 49, original
order/indices retained, never reset. Per class: order_c =
within-class indices sorted by (letter value, index); Lehmer[k] =
#{unused indices < order_c[k]} at step k; P_c(i) = rank of i in the
sorted order (inverse of order_c); parity = sign of P_c; cycles =
cycle decomposition of P_c.

Controls run first (E07 pattern); any failure exits 1 before any
reading: construction verification vs order_report.json, the
known-answer P_c/order_c/Lehmer fixture recorded in J01.md, the
phase2/causality known decrypt (exact), a planted round-trip, the
oracle self-check, and the planted word-gate sentence.

Deterministic, no network, no timestamps. Candidate secrets:
hashes/counts only. Run only in CI. Writes
results/j01_sorting_permutation_anatomy_report.json and prints
exactly one summary line.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from math import factorial
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/081-...
OUT = EXP_DIR / "results" / "j01_sorting_permutation_anatomy_report.json"
ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
PRIMARY_PAGE = ROOT / "raw/web/live/salphaseion/response.bin"
REGIONS = ROOT / "experiments" / "sal_final_search" / "sal_regions.json"
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)
OBJECT_NAMES = ("full256", "after_Z")
CLASS_NAMES = ("B", "C", "D", "E")
DIRECTIONS = ("forward", "reversed")
DIGESTS = ("md5", "sha256")

DECLARED_COUNTS = {
    "objects": 2,
    "classes_per_object": 4,
    "per_class_records": 8,
    "lehmer_streams": 2,
    "text_streams": 8,
    "gate_evaluations": 8,
    "byte_materials": 8,
    "password_forms_per_material": 3,
    "password_materials": 24,
    "blobs": 6,
    "evp_digests": 2,
    "attempts": 288,
    "oracle_material_evaluations": 8,
    "targets": 2,
    "serializations": 2,
}

PHASE2_PLAINTEXT_LENGTH = 648
PHASE2_PLAINTEXT_SHA256 = (
    "e2f9dd65604a3231f8b3301724e8d713a88fffc4b6c7c4aeeb20f58a582b593a"
)
PLANTED_SALT = b"J01PLANT"  # exactly 8 bytes, fixed for determinism
PLANTED_PLAINTEXT = (
    b"This is a planted control message for the digit stream decryption "
    b"probe, and it contains ordinary English words so that the "
    b"structured plaintext scoring gate can recognise sustained readable "
    b"text when the correct key is used to open the sealed message."
)

# Known-answer fixture for order_c / Lehmer / P_c, fixed in J01.md
# before execution: within-class letter values [2, 0, 1, 0].
FIXTURE_VALUES = [2, 0, 1, 0]
FIXTURE_ORDER = [1, 3, 2, 0]
FIXTURE_LEHMER = [1, 2, 1, 0]
FIXTURE_LEHMER_INTEGER = 11
FIXTURE_P = [3, 0, 2, 1]
FIXTURE_CYCLE_LENGTHS = {"1": 1, "3": 1}
FIXTURE_CYCLES = 2
FIXTURE_PARITY = 1


def fail(message: str) -> None:
    raise SystemExit(f"J01 FATAL: {message}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Verified oracle -- the ONLY permitted derivation path (import by path,
# sys.path built from __file__ via the file location; E02 pattern).
# ---------------------------------------------------------------------------


def load_oracle():
    if not ORACLE_PATH.is_file():
        fail(f"missing verified oracle: {ORACLE_PATH}")
    spec = importlib.util.spec_from_file_location("oracle_verified", ORACLE_PATH)
    if spec is None or spec.loader is None:
        fail(f"cannot build import spec for oracle: {ORACLE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["oracle_verified"] = module
    spec.loader.exec_module(module)
    for name in ("is_valid_scalar", "addresses_from_material", "self_check"):
        if not callable(getattr(module, name, None)):
            fail(f"oracle_verified lacks callable {name}")
    return module


ORACLE = load_oracle()

# ---------------------------------------------------------------------------
# Input construction -- copied from
# experiments/076-order-signal-2026-11-29/scripts/d02_order_statistics.py
# build_inputs(), with square()/decode() copied verbatim there from
# experiments/069-prime-balance-2026-10-13/bifid_audit.py (stdlib
# re-expression of 070 probe.py inputs(); attribution per J01.md).
# ---------------------------------------------------------------------------

BIFID_ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"


def square(key: str) -> str:
    return key + "".join(c for c in BIFID_ALPHABET if c not in key)


def decode(text: str, sq: str) -> str:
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
    assert decoded.startswith("BTCSEED")
    keep = [i for i, c in enumerate(decoded[1::2]) if c not in "IO"]
    payload = "".join(decoded[2 * i + 1] for i in keep)
    selector = "".join(decoded[2 * i] for i in keep)
    assert len(payload) == 256 and len(set(payload)) == 23
    assert len(keep) == 256
    return dict(payload=payload, selector=selector, keep=keep)


# ---------------------------------------------------------------------------
# Sorting-permutation anatomy (canonical definitions in J01.md).
# ---------------------------------------------------------------------------


def minimal_bytes(value: int) -> bytes:
    """Big-endian minimal bytes; 0 -> one zero byte (J01.md)."""
    nbytes = max(1, (value.bit_length() + 7) // 8)
    return value.to_bytes(nbytes, "big")


def class_anatomy(values: list[int]) -> dict:
    """Anatomy of one within-class value list (object order).

    Returns internal fields (prefixed _) plus report-safe fields.
    """
    m = len(values)
    order_c = sorted(range(m), key=lambda i: (values[i], i))
    unused = list(range(m))
    lehmer = []
    for k in range(m):
        idx = unused.index(order_c[k])
        lehmer.append(idx)
        unused.pop(idx)
    lehmer_integer = sum(
        lehmer[k] * factorial(m - 1 - k) for k in range(m)
    )
    p_c = [0] * m
    for k, idx in enumerate(order_c):
        p_c[idx] = k
    seen = [False] * m
    cycle_lengths: list[int] = []
    for start in range(m):
        if seen[start]:
            continue
        length = 0
        node = start
        while not seen[node]:
            seen[node] = True
            node = p_c[node]
            length += 1
        cycle_lengths.append(length)
    n_cycles = len(cycle_lengths)
    parity = -1 if (m - n_cycles) % 2 else 1
    length_counts = Counter(cycle_lengths)
    int_bytes = minimal_bytes(lehmer_integer)
    return {
        "size": m,
        "lehmer_digit_count": len(lehmer),
        "lehmer_digits_sha256": sha256_hex(bytes(lehmer)),
        "lehmer_integer_bit_length": lehmer_integer.bit_length(),
        "lehmer_integer_bytes_length": len(int_bytes),
        "lehmer_integer_bytes_sha256": sha256_hex(int_bytes),
        "parity": parity,
        "parity_is_odd": bool(parity == -1),
        "cycle_count": n_cycles,
        "cycle_length_counts": {
            str(length): length_counts[length]
            for length in sorted(length_counts)
        },
        "_order": order_c,
        "_lehmer": lehmer,
        "_lehmer_integer": lehmer_integer,
        "_lehmer_integer_bytes": int_bytes,
        "_p": p_c,
    }


def build_objects(payload: str, selector: str, keep: list[int]) -> dict:
    alphabet = "".join(sorted(set(payload)))
    values_all = [alphabet.index(c) for c in payload]
    positions_by_object = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if keep[i] >= 49],
    }
    objects: dict = {}
    for name in OBJECT_NAMES:
        positions = positions_by_object[name]
        classes: dict = {}
        stream: list[int] = []
        integer_bytes = b""
        for cls in CLASS_NAMES:
            idxs = [i for i in positions if selector[i] == cls]
            vals = [values_all[i] for i in idxs]
            anatomy = class_anatomy(vals)
            anatomy["positions_count"] = len(idxs)
            classes[cls] = anatomy
            stream.extend(anatomy["_lehmer"])
            integer_bytes += anatomy["_lehmer_integer_bytes"]
        objects[name] = {
            "size": len(positions),
            "positions": positions,
            "classes": classes,
            "_lehmer_stream": stream,
            "_digit_bytes": bytes(stream),
            "_integer_bytes": integer_bytes,
        }
    return objects


# ---------------------------------------------------------------------------
# Word scoring -- copied verbatim from
# experiments/077-restricted-decoder-2026-11-30/scripts/e02_direct_readings.py
# (structured_score / COMMON_WORDS; itself copied verbatim from 076
# d08, from 075 c05, from 073 a09_controls.py; A09.md section (d)).
# ---------------------------------------------------------------------------

COMMON_WORDS = sorted({
    "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "ANY", "CAN",
    "HAD", "HER", "WAS", "ONE", "OUR", "OUT", "HAS", "HIS", "HOW", "MAN",
    "NEW", "NOW", "OLD", "SEE", "TWO", "WAY", "WHO", "DID", "ITS", "LET",
    "PUT", "SAY", "SHE", "TOO", "USE", "THAT", "WITH", "HAVE", "THIS",
    "WILL", "YOUR", "FROM", "THEY", "KNOW", "WANT", "BEEN", "GOOD", "MUCH",
    "SOME", "TIME", "VERY", "WHEN", "COME", "HERE", "JUST", "LIKE", "LONG",
    "MAKE", "MANY", "MORE", "ONLY", "OVER", "SUCH", "TAKE", "THAN", "THEM",
    "WELL", "WERE", "WHAT", "YEAR", "WORK", "BACK", "CALL", "FIRST", "WORLD",
    "EVEN", "FIND", "GIVE", "HOUSE", "LARGE", "LEARN", "NEVER", "OTHER",
    "PLACE", "POINT", "RIGHT", "SMALL", "SOUND", "SPELL", "STILL", "STUDY",
    "THOSE", "THERE", "THESE", "THINK", "THREE", "WATER", "WHERE", "WHICH",
    "WRITE", "WOULD", "ABOUT", "AFTER", "AGAIN", "BELOW", "COULD", "EVERY",
    "FIRST", "FOUND", "GREAT", "MIGHT", "MUSIC", "NIGHT", "LIGHT", "UNDER",
    "STORY", "WHILE", "BEGIN", "EARTH", "EYES", "FATHER", "FEET", "FOOD",
    "GROUP", "HANDS", "KIND", "LETTER", "MOTHER", "ONCE", "PAPER", "RIVER",
    "SCHOOL", "SEA", "SECOND", "SENTENCE", "SOMETHING", "THOUGHT", "TOGETHER",
    "WHITE", "CHILDREN", "EXAMPLE", "IMPORTANT", "MOUNTAIN", "QUESTION",
    "ANSWER", "DIFFERENT", "FOLLOW", "PICTURE", "PRIVATE", "KEY", "SEED",
    "BITCOIN", "SECRET", "ADDRESS", "TAKE", "PLANTED", "BRAIN", "WALLET",
}, key=len, reverse=True)

STRUCTURED_COVERAGE_THRESHOLD = 0.65
STRUCTURED_MIN_LENGTH = 128


def structured_score(text: str) -> dict:
    """Greedy longest-match word coverage of the upper-cased text."""
    t = "".join(ch for ch in text.upper() if "A" <= ch <= "Z")
    covered = 0
    i = 0
    while i < len(t):
        hit = 0
        for w in COMMON_WORDS:
            if t.startswith(w, i):
                hit = len(w)
                break
        if hit:
            covered += hit
            i += hit
        else:
            i += 1
    coverage = covered / len(t) if t else 0.0
    top = Counter(t).most_common(1)[0][1] / len(t) if t else 1.0
    return {
        "scored_length": len(t),
        "covered_chars": covered,
        "coverage": coverage,
        "max_char_fraction": top,
        "threshold_coverage": STRUCTURED_COVERAGE_THRESHOLD,
        "threshold_min_length": STRUCTURED_MIN_LENGTH,
        "passes_scoring_half_only": bool(
            len(t) >= STRUCTURED_MIN_LENGTH
            and coverage >= STRUCTURED_COVERAGE_THRESHOLD
            and top <= 0.25),
        "note": ("Scoring half only. Full plaintext gate also requires the "
                 "shuffle-max condition and planted/inverse pass (A09.md d)."),
    }


# Planted English control sentence for the word gate, copied verbatim
# from 077 E02 (141 scored letters, gate vocabulary only).
CONTROL_SENTENCE = (
    "THE FIRST MAN WILL TAKE THE LETTER AND WRITE THE ANSWER AND THE "
    "QUESTION ABOUT THE WATER AND THE EARTH UNDER THE LIGHT AND THE "
    "MOUNTAIN AND THE RIVER AND THE SEA AND THE STORY"
)

# ---------------------------------------------------------------------------
# Established in-repo crypto forms + plaintext gate -- copied from
# experiments/077-restricted-decoder-2026-11-30/scripts/e07_key_material.py
# (which copied them from 075 C04; no new KDF is introduced).
# ---------------------------------------------------------------------------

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


def evp_decrypt(blob_ct: bytes, salt: bytes, password: bytes,
                digest: str) -> bytes:
    key, iv = evp_bytes_to_key(password, salt, digest=digest)
    return aes_cbc_decrypt(key, iv, blob_ct)


# ---------------------------------------------------------------------------
# Blob set: the 6 distinct block-aligned Salted__ ciphertexts of the
# C03 inventory -- copied from 077 E07 (BLOB_PINS + build_blobs,
# which follow 075 C03/C04).
# ---------------------------------------------------------------------------


def b64decode_strict(text: str, label: str) -> bytes:
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        fail(f"{label}: base64 decode failed: {exc}")


def b64decode_padded(text: str) -> bytes:
    """Whitespace-stripped padded decode, as in 075 C03."""
    text = re.sub(r"\s+", "", text)
    return base64.b64decode(text + "=" * (-len(text) % 4))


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

    if len(blobs) != DECLARED_COUNTS["blobs"]:
        fail(f"built {len(blobs)} blobs, expected 6")
    return blobs


# ---------------------------------------------------------------------------
# Byte materials + E07 password forms (definitions in J01.md).
# ---------------------------------------------------------------------------

MATERIAL_KINDS = ("lehmer_digits_bytes", "lehmer_integer_bytes")
FORM_NAMES = ("material_bytes", "sha256_hex_ascii", "decimal_string_ascii")


def build_byte_materials(objects: dict) -> list[dict]:
    materials: list[dict] = []
    for obj_name in OBJECT_NAMES:
        obj = objects[obj_name]
        forward = {
            "lehmer_digits_bytes": obj["_digit_bytes"],
            "lehmer_integer_bytes": obj["_integer_bytes"],
        }
        for kind in MATERIAL_KINDS:
            for direction in DIRECTIONS:
                data = (
                    forward[kind]
                    if direction == "forward"
                    else forward[kind][::-1]
                )
                materials.append({
                    "material_id": f"{obj_name}/{kind}/{direction}",
                    "object": obj_name,
                    "material_kind": kind,
                    "direction": direction,
                    "length": len(data),
                    "material_sha256": sha256_hex(data),
                    "_bytes": data,
                })
    if len(materials) != DECLARED_COUNTS["byte_materials"]:
        fail(f"built {len(materials)} byte materials, expected 8")
    return materials


def build_password_materials(byte_materials: list[dict]) -> list[dict]:
    passwords: list[dict] = []
    for mat in byte_materials:
        data = mat["_bytes"]
        decimal_string = "".join(str(b) for b in data)
        variants = [
            ("material_bytes", data),
            ("sha256_hex_ascii", sha256_hex(data).encode("ascii")),
            ("decimal_string_ascii", decimal_string.encode("ascii")),
        ]
        for form_name, password in variants:
            passwords.append({
                "material_id": f"{mat['material_id']}/{form_name}",
                "byte_material_id": mat["material_id"],
                "material_form": form_name,
                "length": len(password),
                "material_sha256": sha256_hex(password),
                "_password": password,
            })
    if len(passwords) != DECLARED_COUNTS["password_materials"]:
        fail(f"built {len(passwords)} password materials, expected 24")
    return passwords


# ---------------------------------------------------------------------------
# Controls (run first; any failure exits 1 before readings, E07 pattern).
# ---------------------------------------------------------------------------


def run_controls(built: dict, report_doc: dict, objects: dict,
                 blobs: list[dict], byte_materials: list[dict]) -> dict:
    controls: dict = {}

    # 1. Construction verification.
    payload_ok = built["payload"] == report_doc["payload"]
    selector_ok = built["selector"] == report_doc["selector"]
    after_z_size = objects["after_Z"]["size"]
    class_sums_ok = all(
        sum(objects[name]["classes"][cls]["size"] for cls in CLASS_NAMES)
        == objects[name]["size"]
        for name in OBJECT_NAMES
    )
    lehmer_range_ok = True
    order_permutation_ok = True
    for name in OBJECT_NAMES:
        for cls in CLASS_NAMES:
            anatomy = objects[name]["classes"][cls]
            m = anatomy["size"]
            digits = anatomy["_lehmer"]
            if any(
                not (0 <= digits[k] <= m - 1 - k) for k in range(m)
            ):
                lehmer_range_ok = False
            if sorted(anatomy["_order"]) != list(range(m)):
                order_permutation_ok = False
    construction_passed = bool(
        payload_ok and selector_ok and after_z_size == 211
        and class_sums_ok and lehmer_range_ok and order_permutation_ok
    )
    controls["construction_verification"] = {
        "payload_matches_order_report": payload_ok,
        "selector_matches_order_report": selector_ok,
        "after_Z_size": after_z_size,
        "after_Z_size_expected": 211,
        "per_class_sizes_sum_to_object_size": class_sums_ok,
        "lehmer_digits_within_range": lehmer_range_ok,
        "order_c_is_true_permutation": order_permutation_ok,
        "passed": construction_passed,
    }
    if not construction_passed:
        fail("construction verification FAILED; probe inconclusive")

    # 2. Known-answer fixture (values fixed in J01.md).
    fixture = class_anatomy(FIXTURE_VALUES)
    identity_ok = all(
        fixture["_p"][fixture["_order"][k]] == k for k in range(4)
    ) and all(
        fixture["_order"][fixture["_p"][i]] == i for i in range(4)
    )
    fixture_passed = bool(
        fixture["_order"] == FIXTURE_ORDER
        and fixture["_lehmer"] == FIXTURE_LEHMER
        and fixture["_lehmer_integer"] == FIXTURE_LEHMER_INTEGER
        and fixture["_p"] == FIXTURE_P
        and fixture["cycle_count"] == FIXTURE_CYCLES
        and fixture["cycle_length_counts"] == FIXTURE_CYCLE_LENGTHS
        and fixture["parity"] == FIXTURE_PARITY
        and identity_ok
    )
    controls["known_answer_fixture"] = {
        "values": FIXTURE_VALUES,
        "expected_order": FIXTURE_ORDER,
        "expected_lehmer": FIXTURE_LEHMER,
        "expected_lehmer_integer": FIXTURE_LEHMER_INTEGER,
        "expected_p": FIXTURE_P,
        "expected_cycle_count": FIXTURE_CYCLES,
        "expected_cycle_length_counts": FIXTURE_CYCLE_LENGTHS,
        "expected_parity": FIXTURE_PARITY,
        "p_after_order_identity": identity_ok,
        "passed": fixture_passed,
    }
    if not fixture_passed:
        fail("known-answer fixture FAILED; probe inconclusive")

    # 3. Known Phase-2 decrypt (E07 control 1, exact).
    by_id = {b["blob_id"]: b for b in blobs}
    phase2_blob = by_id["phase2"]
    causality_password = (
        hashlib.sha256(b"causality").hexdigest().encode("ascii")
    )
    raw = evp_decrypt(phase2_blob["_ct"], phase2_blob["_salt"],
                      causality_password, "sha256")
    body = strict_unpad(raw)
    phase2_passed = bool(
        body is not None
        and len(body) == PHASE2_PLAINTEXT_LENGTH
        and sha256_hex(body) == PHASE2_PLAINTEXT_SHA256
    )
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
        "passed": phase2_passed,
    }
    if not phase2_passed:
        fail("Phase 2 positive control FAILED; probe inconclusive")

    # 4. Planted round-trip under the full256 forward digit material.
    planted_material = next(
        m for m in byte_materials
        if m["material_id"] == "full256/lehmer_digits_bytes/forward"
    )
    key, iv = evp_bytes_to_key(planted_material["_bytes"],
                               PLANTED_SALT, digest="sha256")
    planted_ct = aes_cbc_encrypt(key, iv, pkcs7_pad(PLANTED_PLAINTEXT))
    recovered_raw = evp_decrypt(planted_ct, PLANTED_SALT,
                                planted_material["_bytes"], "sha256")
    recovered = strict_unpad(recovered_raw)
    gate = plaintext_gate(recovered) if recovered is not None else None
    planted_passed = bool(
        recovered == PLANTED_PLAINTEXT and gate and gate["gate_pass"]
    )
    controls["planted_round_trip"] = {
        "material_id": planted_material["material_id"],
        "material_sha256": planted_material["material_sha256"],
        "digest": "sha256",
        "salt_hex": PLANTED_SALT.hex(),
        "plaintext_length": len(PLANTED_PLAINTEXT),
        "plaintext_sha256": sha256_hex(PLANTED_PLAINTEXT),
        "recovered_exact": recovered == PLANTED_PLAINTEXT,
        "plaintext_gate_pass": bool(gate and gate["gate_pass"]),
        "passed": planted_passed,
    }
    if not planted_passed:
        fail("planted round-trip control FAILED; probe inconclusive")

    # 5. Oracle self-check.
    self_check = ORACLE.self_check()
    oracle_passed = bool(self_check["all_pass"])
    controls["oracle_self_check"] = {
        "all_pass": oracle_passed,
        "address_vectors_pass": sum(
            1 for r in self_check["address_vectors"] if r["pass"]
        ),
        "address_vectors_total": len(self_check["address_vectors"]),
        "pubkey_x_vectors_pass": sum(
            1 for r in self_check["pubkey_x_vectors"] if r["pass"]
        ),
        "pubkey_x_vectors_total": len(self_check["pubkey_x_vectors"]),
        "cross_checks_agree": sum(
            1 for r in self_check["cross_checks"] if r["agree"]
        ),
        "cross_checks_total": len(self_check["cross_checks"]),
        "passed": oracle_passed,
    }
    if not oracle_passed:
        fail("oracle self-check FAILED; probe inconclusive")

    # 6. Planted word-gate sentence (E02 control).
    control_score = structured_score(CONTROL_SENTENCE)
    sentence_passed = bool(control_score["passes_scoring_half_only"])
    controls["planted_word_gate"] = {
        "sentence_scored_length": control_score["scored_length"],
        "sentence_sha256": sha256_hex(CONTROL_SENTENCE.encode("ascii")),
        "structured_score": control_score,
        "passed": sentence_passed,
    }
    if not sentence_passed:
        fail("planted word-gate control FAILED; probe inconclusive")

    controls["all_pass"] = True
    return controls


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    report_doc = json.loads(ORDER_REPORT.read_text(encoding="utf-8"))
    built = build_inputs()
    objects = build_objects(built["payload"], built["selector"], built["keep"])
    blobs = build_blobs()
    byte_materials = build_byte_materials(objects)
    password_materials = build_password_materials(byte_materials)

    controls = run_controls(built, report_doc, objects, blobs, byte_materials)

    alphabet = "".join(sorted(set(built["payload"])))

    # ---- per-object anatomy (report-safe) -------------------------------
    objects_report = []
    for name in OBJECT_NAMES:
        obj = objects[name]
        class_records = []
        combined_parity = 1
        total_cycles = 0
        for cls in CLASS_NAMES:
            anatomy = obj["classes"][cls]
            combined_parity *= anatomy["parity"]
            total_cycles += anatomy["cycle_count"]
            class_records.append({
                "class": cls,
                "size": anatomy["size"],
                "lehmer_digit_count": anatomy["lehmer_digit_count"],
                "lehmer_digits_sha256": anatomy["lehmer_digits_sha256"],
                "lehmer_integer_bit_length":
                    anatomy["lehmer_integer_bit_length"],
                "lehmer_integer_bytes_length":
                    anatomy["lehmer_integer_bytes_length"],
                "lehmer_integer_bytes_sha256":
                    anatomy["lehmer_integer_bytes_sha256"],
                "parity": anatomy["parity"],
                "parity_is_odd": anatomy["parity_is_odd"],
                "cycle_count": anatomy["cycle_count"],
                "cycle_length_counts": anatomy["cycle_length_counts"],
            })
        objects_report.append({
            "object": name,
            "size": obj["size"],
            "combined_parity": combined_parity,
            "combined_parity_is_odd": bool(combined_parity == -1),
            "total_cycles": total_cycles,
            "lehmer_stream_length": len(obj["_lehmer_stream"]),
            "lehmer_stream_sha256": sha256_hex(obj["_digit_bytes"]),
            "lehmer_integer_bytes_length": len(obj["_integer_bytes"]),
            "lehmer_integer_bytes_sha256": sha256_hex(obj["_integer_bytes"]),
            "classes": class_records,
        })

    # ---- text readings ---------------------------------------------------
    text_streams = []
    gate_passes_text = 0
    for name in OBJECT_NAMES:
        stream = objects[name]["_lehmer_stream"]
        for direction in DIRECTIONS:
            digits = stream if direction == "forward" else stream[::-1]
            for map_name in ("mod23_alphabet", "mod26_az"):
                if map_name == "mod23_alphabet":
                    text = "".join(alphabet[d % 23] for d in digits)
                else:
                    text = "".join(chr(ord("A") + (d % 26)) for d in digits)
                score = structured_score(text)
                if score["passes_scoring_half_only"]:
                    gate_passes_text += 1
                text_streams.append({
                    "object": name,
                    "direction": direction,
                    "map": map_name,
                    "length": len(text),
                    "stream_sha256": sha256_hex(text.encode("ascii")),
                    "gate_grade": bool(len(text) >= STRUCTURED_MIN_LENGTH),
                    "structured_score": score,
                    "gate_pass_scoring_half": bool(
                        score["passes_scoring_half_only"]
                    ),
                })

    # ---- key material vs the 6 C03 blobs (288 attempts) ------------------
    records = []
    gate_passes = []
    padding_valid_count = 0
    for blob in blobs:
        for material in password_materials:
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
    if len(records) != DECLARED_COUNTS["attempts"]:
        fail(f"attempt count {len(records)} != declared 288")

    # ---- oracle checks on the same 8 byte materials ----------------------
    hits: list[dict] = []
    oracle_checks = []
    oracle_comparisons = 0
    valid_materials = 0
    for mat in byte_materials:
        data = mat["_bytes"]
        valid = bool(ORACLE.is_valid_scalar(data))
        check = {
            "material_id": mat["material_id"],
            "length": len(data),
            "material_sha256": mat["material_sha256"],
            "valid_scalar": valid,
            "comparisons": 0,
            "addresses_sha256": None,
        }
        if valid:
            valid_materials += 1
            addresses = ORACLE.addresses_from_material(data)
            check["addresses_sha256"] = {
                serialization: sha256_hex(address.encode("ascii"))
                for serialization, address in addresses.items()
            }
            for serialization in ("compressed", "uncompressed"):
                check["comparisons"] += len(TARGETS)
                if addresses[serialization] in TARGETS:
                    hits.append({
                        "material_id": mat["material_id"],
                        "address": addresses[serialization],
                        "serialization": serialization,
                    })
        oracle_comparisons += check["comparisons"]
        oracle_checks.append(check)
    if len(oracle_checks) != DECLARED_COUNTS["oracle_material_evaluations"]:
        fail(f"oracle evaluations {len(oracle_checks)} != declared 8")

    executed_counts = {
        "objects": len(objects_report),
        "classes_per_object": len(CLASS_NAMES),
        "per_class_records": sum(
            len(o["classes"]) for o in objects_report
        ),
        "lehmer_streams": len(objects_report),
        "text_streams": len(text_streams),
        "gate_evaluations": len(text_streams),
        "byte_materials": len(byte_materials),
        "password_forms_per_material": len(FORM_NAMES),
        "password_materials": len(password_materials),
        "blobs": len(blobs),
        "evp_digests": len(DIGESTS),
        "attempts": len(records),
        "oracle_material_evaluations": len(oracle_checks),
        "targets": len(TARGETS),
        "serializations": 2,
    }
    for key, value in DECLARED_COUNTS.items():
        if executed_counts.get(key) != value:
            fail(f"executed count {key}={executed_counts.get(key)} "
                 f"!= declared {value}")

    summary = (
        f"J01 sorting-permutation anatomy: objects=2 classes=8 "
        f"text_gate_passes={gate_passes_text} attempts=288 "
        f"padding_valid={padding_valid_count} "
        f"gate_passes={len(gate_passes)} oracle_evaluations=8 "
        f"oracle_valid={valid_materials} "
        f"oracle_comparisons={oracle_comparisons} hits={len(hits)} "
        f"controls_all_pass:{controls['all_pass']}"
    )

    report = {
        "agent": "J01",
        "experiment": "081-order-as-carrier-2026-12-06",
        "script": "experiments/081-order-as-carrier-2026-12-06/scripts/"
                  "j01_sorting_permutation_anatomy.py",
        "summary": summary,
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "targets": list(TARGETS),
        "alphabet": alphabet,
        "objects": objects_report,
        "text_streams": text_streams,
        "text_gate_passes_scoring_half": gate_passes_text,
        "byte_materials": [
            {k: v for k, v in m.items() if not k.startswith("_")}
            for m in byte_materials
        ],
        "password_materials": [
            {k: v for k, v in m.items() if not k.startswith("_")}
            for m in password_materials
        ],
        "blobs": [
            {k: v for k, v in b.items() if not k.startswith("_")}
            for b in blobs
        ],
        "key_material": {
            "forms": list(FORM_NAMES),
            "digests": list(DIGESTS),
            "attempts_executed": len(records),
            "padding_valid": padding_valid_count,
            "plaintext_gate_passes": gate_passes,
            "attempts": records,
        },
        "oracle_checks": oracle_checks,
        "oracle_valid_materials": valid_materials,
        "oracle_comparisons_executed": oracle_comparisons,
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib); no fallback, no local EC",
            "functions_used": [
                "is_valid_scalar",
                "addresses_from_material",
                "self_check",
            ],
        },
        "definitions": (
            "Canonical objects and all forms as pre-registered in "
            "agents/J01.md: order_c = within-class indices sorted by "
            "(letter value, index); Lehmer[k] = #{unused indices < "
            "order_c[k]}; Lehmer integer = factorial-base value of "
            "the class digits; P_c(i) = rank of i in order_c; parity "
            "= (-1)^(m - cycles(P_c)); byte materials = Lehmer digit "
            "bytes and concatenated per-class Lehmer integer "
            "big-endian minimal bytes, forward and byte-reversed."
        ),
        "limitations": (
            "The word gate is the A09 scoring half only (coverage "
            ">= 0.65 over >= 128 chars, no char > 25%); a J01 reading "
            "counts only with J09's planted-carrier control and the "
            "program acceptance gates. Oracle comparisons are "
            "executed only for valid 32-byte scalar materials "
            "(declared maximum 32); materials of other lengths are "
            "evaluated and recorded as not valid scalars."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
