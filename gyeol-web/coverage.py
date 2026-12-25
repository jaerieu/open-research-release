"""Run with the public main 0b26593 package on PYTHONPATH. CPU only."""
from collections import Counter
import json
import sys
from gyeol_bench.oracle import generate_procedural_dataset

rows = generate_procedural_dataset(seed=20261122, count=800)
counts = {c:Counter(r.turns[0].unit for r in rows if r.condition == c) for c in "ABCDE"}
print(json.dumps(counts,indent=2,sort_keys=True))
if [sum(counts[c].values()) for c in "ABCDE"] != [400,100,100,100,100]:
    sys.exit("condition count mismatch")
if any(sorted(counts[c].values()) != [25]*4 for c in "BCDE"):
    sys.exit("missing or unbalanced unit groups")
if set(counts["D"]) != {"mg","K_USD","cm","mL"}:
    sys.exit("unexpected D units")
# 25 episodes per family. Alternate the two target scales within each family.
for unit in counts["D"]:
    targets = Counter(r.expected_unit for r in rows if r.condition == "D" and r.turns[0].unit == unit)
    if sorted(targets.values()) != [12, 13]:
        sys.exit("D target scale tied to unit family")
