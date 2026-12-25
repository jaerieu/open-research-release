"""Recount conflicts by difference weight in two explicit affine spaces."""
from collections import Counter
from math import comb
from pathlib import Path
import json
import sys
from neighborhood import span
from seed527 import build
from verify import check, parse


def rm25():
    # Evaluate the squarefree monomials of degree <= 2 at all 32 binary points.
    space = {0}
    for mask in range(32):
        if mask.bit_count() <= 2:
            v = sum(1 << x for x in range(32) if (x & mask) == mask)
            space |= {s ^ v for s in space}
    if len(space) != 65536:
        raise ValueError('RM(2,5) must have dimension 16')
    return space


def census(origin, space, code):
    vertices = {s ^ origin for s in space if (s ^ origin).bit_count() == 15}
    if not set(code) <= vertices:
        raise ValueError('unexpected codeword outside the affine space')
    generators = Counter()
    edges = Counter()
    for z in space:
        w = z.bit_count()
        if 0 < w < 12:
            generators[w] += 1
            # Take the smaller endpoint of every unordered pair.
            edges[w] += sum(x < (x ^ z) and (x ^ z) in vertices for x in vertices)
    return dict(code_size=len(code), vertices=len(vertices), all_pairs=comb(len(vertices), 2),
                short_differences=dict(sorted(generators.items())),
                conflicts_by_weight=dict(sorted(edges.items())), conflicts=sum(edges.values()))


if __name__ == '__main__':
    raw = Path(sys.argv[1]).read_bytes()
    if check(raw)['sha256'] != '5c1148e859a3784d6511cf9b6b207132092fe0191ca71e5beaea349761f06a9e':
        raise ValueError('expected the public 646H input')
    code = parse(raw)
    print(json.dumps(dict(public646H=census(*span(code), code),
                          rm25_plus_e0=census(1, rm25(), build())), indent=2))
