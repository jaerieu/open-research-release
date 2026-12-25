"""Exact verifier for binary constant-weight (32, d>=12, 15) witnesses."""

import argparse
import hashlib
import itertools
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def parse(raw, count=646, binary=False):
    """Reject malformed bytes, noncanonical widths, padding, blanks and duplicates."""
    if count < 2 or count > 2511:
        raise ValueError("expected count must be between 2 and 2511 (see upper.py)")
    lines = raw.replace(b"\r\n", b"\n").removesuffix(b"\n").split(b"\n")
    if not binary and lines[0] == b"$BASE=16":
        lines = lines[1:]
    if len(lines) != count:
        raise ValueError(f"expected {count} rows, got {len(lines)}")
    pattern = re.compile(rb"[01]{32}" if binary else rb"[a-fA-F0-9]{8}")
    words = {}
    for row, data in enumerate(lines, 1):
        if not pattern.fullmatch(data):
            raise ValueError(f"invalid format at word {row}")
        x = int(data, 2 if binary else 16)
        if x.bit_count() != 15:
            raise ValueError(f"weight {x.bit_count()} at word {row}, expected 15")
        if x in words:
            raise ValueError(f"duplicate words {words[x]} and {row}")
        words[x] = row
    return tuple(words)


def check(raw, count=646, binary=False):
    words = parse(raw, count, binary)
    distances = Counter()
    for (i, x), (j, y) in itertools.combinations(enumerate(words, 1), 2):
        d = (x ^ y).bit_count()
        # Also compare via support intersection, with a separate bit-count routine.
        if d != 30 - 2 * bin(x & y).count("1"):
            raise ArithmeticError("intersection and Hamming metrics disagree")
        if d < 12:
            raise ValueError(f"distance {d} at words {i}, {j}")
        distances[d] += 1
    if sum(distances.values()) != math.comb(count, 2):
        raise ArithmeticError("incomplete pair enumeration")
    canonical = b"".join(x.to_bytes(4, "big") for x in sorted(words))
    return {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sorted_u32be_sha256": hashlib.sha256(canonical).hexdigest(),
        "length": 32, "weight": 15, "size": count,
        "unordered_pairs": math.comb(count, 2),
        "minimum_hamming_distance": min(distances),
        "distance_histogram": dict(sorted(distances.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--count", type=int, default=646)
    parser.add_argument("--binary", action="store_true", help="32 ASCII bits per row")
    parser.add_argument("--neighborhood", action="store_true",
                        help="also analyze the affine span if its dimension is at most 16")
    opts = parser.parse_args()
    try:
        with opts.path.open("rb") as stream:
            raw = stream.read(100001)
        if len(raw) > 100000:
            raise ValueError("input exceeds 100000 bytes")
        result = check(raw, opts.count, opts.binary)
        if opts.neighborhood:
            from neighborhood import analyze
            result["affine"] = analyze(parse(raw, opts.count, opts.binary))
    except (ValueError, OSError, ArithmeticError) as err:
        print(json.dumps({"error": str(err)}), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
