"""Check public constant-weight witnesses against a pinned data manifest."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from neighborhood import analyze, span
from upper import certificate
from verify import check, parse


def upper_in_pool(code):
    """Match every omitted point of the affine weight-15 slice to a codeword."""
    origin, linear = span(code)
    pool = {x ^ origin for x in linear if (x ^ origin).bit_count() == 15}
    adj = {x: sorted(y for y in code if (x ^ y).bit_count() < 12)
           for x in pool - code}
    matching = {}

    def augment(x, seen):
        for y in adj[x]:
            if y in seen:
                continue
            seen.add(y)
            if y not in matching or augment(matching[y], seen):
                matching[y] = x
                return True
        return False

    for x in sorted(adj):
        if not augment(x, set()):
            raise ArithmeticError("matching does not certify optimality")
    if (set(matching.values()) != pool - code or len(matching) != len(adj)
            or any(y not in code or (x ^ y).bit_count() >= 12
                   for y, x in matching.items())):
        raise ArithmeticError("invalid matching")
    return {"dimension": len(linear).bit_length()-1, "size_of_pool": len(pool),
            "disjoint_conflicts": len(matching), "upper_in_pool": len(pool)-len(matching)}


def audit(directory):
    manifest = json.loads(Path(__file__).with_name("sources.json").read_text())
    results, sets = {}, {}
    for item in manifest["inputs"]:
        name, size = item["name"], item["size"]
        if directory is None:
            with urlopen(item["source"], timeout=35) as stream:
                raw = stream.read(100001)
        else:
            raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError("source hash changed: " + name)
        results[name] = check(raw, size)
        sets[name] = set(parse(raw, size))
    lead = sets["a32.12.15.646.hex"]
    offset, space = span(lead)
    distinct = set()
    for name, c in sets.items():
        if len(c) == 646:
            distances = tuple(results[name]["distance_histogram"].items())
            if distances in distinct:
                raise ArithmeticError("cannot distinguish codes from distributions")
            distinct.add(distances)
            results[name]["added_vs_lead"] = len(c - lead)
            results[name]["outside_lead_affine_span"] = sum(x ^ offset not in space for x in c)
            results[name]["affine"] = analyze(c)
        elif len(c) == 607:
            results[name]["matching"] = upper_in_pool(c)
    return {"upper_certificate": certificate(), "distinct_646_histograms": len(distinct),
            "total_unordered_pairs": sum(v["unordered_pairs"] for v in results.values()),
            "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--directory", type=Path, help="read predownloaded files locally")
    group.add_argument("--fetch", action="store_true", help="read public witnesses into memory")
    args = parser.parse_args()
    print(json.dumps(audit(args.directory), indent=2))
