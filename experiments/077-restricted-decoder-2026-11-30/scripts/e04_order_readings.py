"""E04 (Batch 005 / Experiment 077): order readings of the restricted sets.

The D04 finding (Experiment 076, CI-verified) is that the payload
letters in the localised restriction -- columns {4, 9} (mod 16) and
selector classes {B, D} -- are unusually ORDERED (072 row statistic
414.9998 on full256 / 350.7997 on after_Z vs null means ~332 / ~271).
This probe tests sorted / near-sorted structure DIRECTLY on the 14
restricted subsequences, and asks whether any subsequence is a known
plaintext under the repo's existing anagram / wordlist scoring. No new
scoring function is invented here.

Construction (re-derived in this script, same construction as the
shared Batch 005 context and 076 D02):

  payload / selector are read from
  experiments/072-prime-bit-selector-2026-10-14/order_report.json
  ("payload": 256 letters; "selector": 256 aligned B/C/D/E symbols).
  Objects:
    full256 = all 256 positions, original indices 0..255;
    after_Z = the 211 positions AFTER the sole Z in the payload
              (original indices > index of Z; indices are NOT reset,
              so column labels stay original_index mod 16, exactly as
              in 072 / D02).
  Restrictions per object (7 each, 14 subsequences total):
    cols_only        original_index mod 16 in {4, 9}
    classes_only     aligned selector symbol in {B, D}
    cols_and_classes both conditions
    col_4            original_index mod 16 == 4
    col_9            original_index mod 16 == 9
    class_B          aligned selector symbol == B
    class_D          aligned selector symbol == D
  Subsequence order is the original payload order in every case.

Measures per subsequence (5 declared measure groups):
  (1) ascending runs: a run continues while the next letter is >= the
      current letter (non-decreasing). This definition is forced by
      the sorted-string control below: a sorted string with repeated
      letters must still be ONE run. Recorded: number of runs and
      mean run length (= length / runs).
  (2) inversions relative to the subsequence's own sorted order:
      pairs i < j with s[i] > s[j] (strict), plus the normalised
      inversion fraction inversions / (n * (n - 1) / 2) (0.0 if n < 2).
  (3) longest ascending contiguous run (same non-decreasing rule).
  (4) the repo's structured / wordlist score of the subsequence as
      text: structured_score copied VERBATIM from
      experiments/075-digitstream-blobs-2026-11-29/scripts/
      c05_digitstream_positional.py (which copied it verbatim from
      experiments/073-positional-decoder-2026-11-29/scripts/
      a09_controls.py, the A09 plaintext gate; coverage >= 0.65 over
      >= 128 scored A-Z chars, no char > 25%). Scoring half only.
  (5) exact / anagram / subset-bag checks of the subsequence's letter
      bag against the fixed primary word/phrase list (9 words):
      BTCSEED, SHAKMODEST, THESEEDISPLANTED, CAUSALITY, PRIVATEKEY,
      TAKETHEPRIVATEKEY, YINYANG, MATRIXSUMLIST,
      LASTWORDSBEFOREARCHICHOICE.
      Match types, in precedence order:
        exact      subsequence text == word
        anagram    letter bags equal (Counter equality), not exact
        subset-bag Counter(word) is a sub-multiset of
                   Counter(subsequence) (the word's letters can be
                   formed from the subsequence's bag), not exact/anagram
        none       otherwise
      14 subsequences x 9 words = 126 word checks.

Oracle (conditional only): if any subsequence exactly equals or is an
anagram of a listed word, sha256 of that word's ASCII is checked as a
32-byte material via
experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py
(imported by file path; addresses_from_material; both serializations
x both targets 1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe /
17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa; 4 checks per triggering pair).
The oracle is loaded lazily, only if such a trigger occurs. No other
oracle checks are performed. This probe contains NO local EC
implementation and NO fallback derivation.

Controls (exit 1 on any failure):
  * sorted synthetic: "ABCDEFGHIJKLMNOPQRSTUVWXYZ" must give
    inversion fraction 0.0 and exactly one ascending run;
  * reversed synthetic: "ZYXWVUTSRQPONMLKJIHGFEDCBA" (distinct
    letters) must give the maximal inversion count n*(n-1)/2 = 325
    and inversion fraction 1.0;
  * planted anagram pair: ("LISTEN", "SILENT") must be classified
    "anagram" by the same match function used for the word checks
    (with ("LISTEN", "LISTEN") = "exact" and ("LISTEN", "STONE") =
    "none" as companion checks of the same function).

Writes results/e04_order_readings_report.json (hashes/counts only --
no subsequence text is recorded) and prints a one-line summary.
Deterministic; standard library only (numpy permitted but not needed).
No network. Run only in CI.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # repo root
EXP_DIR = Path(__file__).resolve().parents[1]  # experiments/077-...
OUT = EXP_DIR / "results" / "e04_order_readings_report.json"

ORDER_REPORT = (
    ROOT / "experiments/072-prime-bit-selector-2026-10-14/order_report.json"
)
ORACLE_PATH = (
    ROOT
    / "experiments/074-oracle-recheck-2026-11-29/scripts/oracle_verified.py"
)

TARGETS = (
    "1GSMG1JC9wtdSwfwApgj2xcmJPAwx7prBe",
    "17ucy1K9ZUAaoY6JVtM932W9jUp5LXfyHa",
)

WORDS = (
    "BTCSEED",
    "SHAKMODEST",
    "THESEEDISPLANTED",
    "CAUSALITY",
    "PRIVATEKEY",
    "TAKETHEPRIVATEKEY",
    "YINYANG",
    "MATRIXSUMLIST",
    "LASTWORDSBEFOREARCHICHOICE",
)

OBJECTS = ("full256", "after_Z")
RESTRICTIONS = (
    "cols_only",
    "classes_only",
    "cols_and_classes",
    "col_4",
    "col_9",
    "class_B",
    "class_D",
)

DECLARED_COUNTS = {
    "objects": 2,
    "restrictions_per_object": 7,
    "subsequences": 14,
    "measure_groups_per_subsequence": 5,
    "words_checked_per_subsequence": 9,
    "word_checks": 126,
    # Conditional: only on an exact/anagram trigger, per triggering
    # (subsequence, word) pair: 1 material x 2 serializations x 2 targets.
    "oracle_checks_per_trigger": 4,
}


def fail(msg: str) -> None:
    raise SystemExit(f"E04 FAIL: {msg}")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Construction -- payload/selector from order_report.json (072); objects
# and restrictions exactly as declared in the module docstring.
# ---------------------------------------------------------------------------


def build_subsequences() -> list[dict]:
    if not ORDER_REPORT.is_file():
        fail(f"missing order report: {ORDER_REPORT}")
    doc = json.loads(ORDER_REPORT.read_text())
    payload = doc["payload"]
    selector = doc["selector"]
    if len(payload) != 256 or len(selector) != 256:
        fail(
            f"payload/selector lengths {len(payload)}/{len(selector)} != 256"
        )
    if payload.count("Z") != 1:
        fail(f"payload Z count {payload.count('Z')} != 1 (sole Z required)")
    z_index = payload.index("Z")

    object_indices = {
        "full256": list(range(256)),
        "after_Z": [i for i in range(256) if i > z_index],
    }
    if len(object_indices["after_Z"]) != 211:
        fail(
            f"after_Z size {len(object_indices['after_Z'])} != 211 "
            f"(z_index={z_index})"
        )

    def keep(restriction: str, i: int) -> bool:
        col = i % 16
        cls = selector[i]
        if restriction == "cols_only":
            return col in (4, 9)
        if restriction == "classes_only":
            return cls in ("B", "D")
        if restriction == "cols_and_classes":
            return col in (4, 9) and cls in ("B", "D")
        if restriction == "col_4":
            return col == 4
        if restriction == "col_9":
            return col == 9
        if restriction == "class_B":
            return cls == "B"
        if restriction == "class_D":
            return cls == "D"
        fail(f"unknown restriction {restriction!r}")

    subsequences = []
    for obj in OBJECTS:
        for restriction in RESTRICTIONS:
            indices = [i for i in object_indices[obj] if keep(restriction, i)]
            text = "".join(payload[i] for i in indices)
            subsequences.append(
                {
                    "object": obj,
                    "restriction": restriction,
                    "name": f"{obj}|{restriction}",
                    "indices": indices,
                    "text": text,
                }
            )
    if len(subsequences) != 14:
        fail(f"built {len(subsequences)} subsequences != 14")
    return subsequences


# ---------------------------------------------------------------------------
# Structured-plaintext scorer -- copied verbatim from
# experiments/075-digitstream-blobs-2026-11-29/scripts/
# c05_digitstream_positional.py, which copied it verbatim from
# experiments/073-positional-decoder-2026-11-29/scripts/a09_controls.py
# (COMMON_WORDS / STRUCTURED_* / structured_score; A09.md section (d)).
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


# ---------------------------------------------------------------------------
# Order measures (definitions in the module docstring).
# ---------------------------------------------------------------------------


def ascending_runs(text: str) -> list[int]:
    """Lengths of the maximal non-decreasing contiguous runs."""
    if not text:
        return []
    runs = []
    current = 1
    for prev, cur in zip(text, text[1:]):
        if cur >= prev:
            current += 1
        else:
            runs.append(current)
            current = 1
    runs.append(current)
    return runs


def inversion_count(text: str) -> int:
    """Pairs i < j with text[i] > text[j] (strict), vs its sorted order."""
    inversions = 0
    for i in range(len(text)):
        for j in range(i + 1, len(text)):
            if text[i] > text[j]:
                inversions += 1
    return inversions


def order_measures(text: str) -> dict:
    n = len(text)
    runs = ascending_runs(text)
    inversions = inversion_count(text)
    max_pairs = n * (n - 1) // 2
    return {
        "runs": {
            "count": len(runs),
            "mean_length": (n / len(runs)) if runs else 0.0,
            "run_lengths": runs,
        },
        "inversions": {
            "count": inversions,
            "max_pairs": max_pairs,
            "normalised_fraction": (
                inversions / max_pairs if max_pairs else 0.0
            ),
        },
        "longest_ascending_run": max(runs) if runs else 0,
    }


def match_type(text: str, word: str) -> str:
    """exact / anagram / subset-bag / none, in that precedence order.

    subset-bag: Counter(word) is a sub-multiset of Counter(text).
    """
    if text == word:
        return "exact"
    text_bag = Counter(text)
    word_bag = Counter(word)
    if text_bag == word_bag:
        return "anagram"
    if all(text_bag[ch] >= count for ch, count in word_bag.items()):
        return "subset-bag"
    return "none"


# ---------------------------------------------------------------------------
# Verified oracle -- loaded lazily, ONLY if an exact/anagram trigger
# occurs (import by path; no fallback, no local EC).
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
    for name in ("is_valid_scalar", "addresses_from_material"):
        if not callable(getattr(module, name, None)):
            fail(f"oracle_verified lacks callable {name}")
    return module


def oracle_check_word(word: str, oracle, hits: list) -> dict:
    """sha256(word ASCII) as material; both serializations x targets."""
    material = hashlib.sha256(word.encode("ascii")).digest()
    record = {
        "word": word,
        "material_sha256": sha256_hex(material),
        "valid_scalar": bool(oracle.is_valid_scalar(material)),
        "checks": 0,
        "addresses_sha256": None,
    }
    if record["valid_scalar"]:
        addresses = oracle.addresses_from_material(material)
        record["addresses_sha256"] = {
            serialization: sha256_hex(address.encode("ascii"))
            for serialization, address in addresses.items()
        }
        for serialization in ("compressed", "uncompressed"):
            record["checks"] += len(TARGETS)
            if addresses[serialization] in TARGETS:
                hits.append(
                    {
                        "word": word,
                        "material_form": "sha256_word_ascii",
                        "address": addresses[serialization],
                        "serialization": serialization,
                    }
                )
    return record


# ---------------------------------------------------------------------------
# Controls (exit 1 on any failure)
# ---------------------------------------------------------------------------


def run_controls() -> dict:
    controls: dict = {}

    sorted_text = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    sorted_measures = order_measures(sorted_text)
    controls["sorted_synthetic"] = {
        "text_length": len(sorted_text),
        "inversion_fraction": sorted_measures["inversions"][
            "normalised_fraction"
        ],
        "inversion_count": sorted_measures["inversions"]["count"],
        "runs_count": sorted_measures["runs"]["count"],
        "longest_ascending_run": sorted_measures["longest_ascending_run"],
        "criterion": "inversion fraction == 0.0 and runs == 1",
        "pass": bool(
            sorted_measures["inversions"]["normalised_fraction"] == 0.0
            and sorted_measures["runs"]["count"] == 1
        ),
    }

    reversed_text = "ZYXWVUTSRQPONMLKJIHGFEDCBA"
    reversed_measures = order_measures(reversed_text)
    max_pairs = len(reversed_text) * (len(reversed_text) - 1) // 2
    controls["reversed_synthetic"] = {
        "text_length": len(reversed_text),
        "inversion_count": reversed_measures["inversions"]["count"],
        "max_pairs": max_pairs,
        "inversion_fraction": reversed_measures["inversions"][
            "normalised_fraction"
        ],
        "criterion": "inversion count == maximal n*(n-1)/2 and fraction == 1.0",
        "pass": bool(
            reversed_measures["inversions"]["count"] == max_pairs
            and reversed_measures["inversions"]["normalised_fraction"] == 1.0
        ),
    }

    anagram_found = match_type("LISTEN", "SILENT")
    exact_found = match_type("LISTEN", "LISTEN")
    none_found = match_type("LISTEN", "STONE")
    controls["planted_anagram_pair"] = {
        "pair": ["LISTEN", "SILENT"],
        "match_type_found": anagram_found,
        "companion_exact": exact_found,
        "companion_none": none_found,
        "criterion": (
            "planted pair classified 'anagram'; companions 'exact'/'none'"
        ),
        "pass": bool(
            anagram_found == "anagram"
            and exact_found == "exact"
            and none_found == "none"
        ),
    }

    controls["all_pass"] = bool(
        controls["sorted_synthetic"]["pass"]
        and controls["reversed_synthetic"]["pass"]
        and controls["planted_anagram_pair"]["pass"]
    )
    return controls


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------


def main() -> int:
    subsequences = build_subsequences()
    controls = run_controls()

    hits: list[dict] = []
    oracle_records: list[dict] = []
    oracle_checks_executed = 0
    oracle = None  # loaded lazily on the first exact/anagram trigger

    results: list[dict] = []
    word_checks_executed = 0
    gate_passes = 0
    match_counts = Counter()

    for sub in subsequences:
        text = sub["text"]
        measures = order_measures(text)
        score = structured_score(text)
        if score["passes_scoring_half_only"]:
            gate_passes += 1

        word_results = []
        for word in WORDS:
            kind = match_type(text, word)
            match_counts[kind] += 1
            word_checks_executed += 1
            entry = {"word": word, "match_type": kind}
            if kind in ("exact", "anagram"):
                if oracle is None:
                    oracle = load_oracle()
                record = oracle_check_word(word, oracle, hits)
                record = dict(record, subsequence=sub["name"])
                oracle_records.append(record)
                oracle_checks_executed += record["checks"]
                entry["oracle_material_sha256"] = record["material_sha256"]
                entry["oracle_checks"] = record["checks"]
            word_results.append(entry)

        results.append(
            {
                "name": sub["name"],
                "object": sub["object"],
                "restriction": sub["restriction"],
                "length": len(text),
                "sha256": sha256_hex(text.encode("ascii")),
                "letter_bag": dict(sorted(Counter(text).items())),
                "order_measures": measures,
                "structured_score": score,
                "gate_pass_scoring_half": bool(
                    score["passes_scoring_half_only"]
                ),
                "word_checks": word_results,
            }
        )

    executed_counts = {
        "objects": len(OBJECTS),
        "restrictions_per_object": len(RESTRICTIONS),
        "subsequences": len(results),
        "measure_groups_per_subsequence": DECLARED_COUNTS[
            "measure_groups_per_subsequence"
        ],
        "words_checked_per_subsequence": len(WORDS),
        "word_checks": word_checks_executed,
        "oracle_triggers": len(oracle_records),
        "oracle_checks": oracle_checks_executed,
    }

    report = {
        "agent": "E04",
        "experiment": "077-restricted-decoder-2026-11-30",
        "script": "experiments/077-restricted-decoder-2026-11-30/scripts/"
                  "e04_order_readings.py",
        "summary": {
            "assignment": "Order readings of the 14 restricted "
                          "subsequences: runs, inversions vs own sorted "
                          "order, longest ascending run, repo structured "
                          "score, exact/anagram/subset-bag word checks",
            "subsequences": len(results),
            "word_checks": word_checks_executed,
            "match_counts": dict(sorted(match_counts.items())),
            "gate_passes_scoring_half": gate_passes,
            "oracle_triggers": len(oracle_records),
            "oracle_checks_executed": oracle_checks_executed,
            "hits": len(hits),
            "controls_all_pass": controls["all_pass"],
        },
        "declared_counts": DECLARED_COUNTS,
        "executed_counts": executed_counts,
        "controls": controls,
        "hits": hits,
        "oracle_records": oracle_records,
        "subsequences": results,
        "targets": list(TARGETS),
        "words": list(WORDS),
        "construction": {
            "source": "experiments/072-prime-bit-selector-2026-10-14/"
                      "order_report.json fields 'payload' and 'selector'",
            "objects": "full256 = all 256 positions; after_Z = 211 "
                       "positions with original index > index of the "
                       "sole Z (indices not reset; columns are "
                       "original_index mod 16)",
            "restrictions": "cols_only: col in {4,9}; classes_only: "
                            "selector in {B,D}; cols_and_classes: both; "
                            "col_4 / col_9: single column; class_B / "
                            "class_D: single selector class",
            "order": "original payload order preserved in every "
                     "subsequence",
        },
        "definitions": {
            "ascending_run": "maximal contiguous run continuing while "
                             "next letter >= current letter "
                             "(non-decreasing)",
            "inversions": "pairs i<j with s[i] > s[j], relative to the "
                          "subsequence's own sorted order; normalised "
                          "fraction = inversions / (n*(n-1)/2), 0.0 "
                          "if n < 2",
            "subset_bag": "Counter(word) is a sub-multiset of "
                          "Counter(subsequence)",
            "match_precedence": "exact > anagram > subset-bag > none",
        },
        "plaintext_gate_source": (
            "structured_score copied verbatim from "
            "experiments/075-digitstream-blobs-2026-11-29/scripts/"
            "c05_digitstream_positional.py (itself copied verbatim "
            "from experiments/073-positional-decoder-2026-11-29/"
            "scripts/a09_controls.py; A09 plaintext gate, scoring "
            "half only)"
        ),
        "oracle": {
            "module": "experiments/074-oracle-recheck-2026-11-29/scripts/"
                      "oracle_verified.py",
            "import": "by file path (importlib), loaded lazily only on "
                      "an exact/anagram trigger; no fallback, no local EC",
            "functions_used": ["is_valid_scalar", "addresses_from_material"],
            "material": "sha256 of the triggered word's ASCII bytes",
        },
        "limitations": (
            "Structured score is the A09 scoring half only (its "
            ">= 128-char minimum means short restricted subsequences "
            "cannot pass it by construction; recorded, not hidden). "
            "Subset-bag is a bag containment check, not a contiguous "
            "reading. No oracle check is performed for subset-bag or "
            "none matches, per the E04 assignment."
        ),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n")

    print(
        "E04 order-readings: subsequences={subs}/{decl} word_checks={wc} "
        "exact={ex} anagram={an} subset={sb} gate_passes={gate} "
        "oracle_checks={oc} hits={hits} controls_pass={ctrl} -> {path}".format(
            subs=len(results),
            decl=DECLARED_COUNTS["subsequences"],
            wc=word_checks_executed,
            ex=match_counts.get("exact", 0),
            an=match_counts.get("anagram", 0),
            sb=match_counts.get("subset-bag", 0),
            gate=gate_passes,
            oc=oracle_checks_executed,
            hits=len(hits),
            ctrl=controls["all_pass"],
            path=OUT.relative_to(ROOT),
        )
    )
    # Exit 1 on control failure (assignment discipline); otherwise the
    # readings are recorded, never asserted.
    return 0 if controls["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
