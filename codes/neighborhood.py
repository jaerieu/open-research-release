"""An exact local test restricted to the affine span of a verified witness."""

from collections import Counter


def span(code):
    offset = min(code)
    space = {0}
    for word in sorted(code):
        delta = word ^ offset
        if delta not in space:
            if len(space) >= 2**16:
                raise ValueError("dimension exceeds 16, skip --neighborhood")
            space |= {x ^ delta for x in space}
    return offset, space


def gain(candidates, budget):
    """Find budget+1 mutually compatible words conflicting with <=budget old words."""
    def extend(pool, selected, conflicts):
        missing = budget + 1 - len(selected)
        if missing == 0:
            return selected, conflicts
        for i, (x, bad) in enumerate(pool):
            if len(pool) - i < missing:
                return None
            remove = conflicts | bad
            if len(remove) > budget:
                continue
            rest = [(y, other) for y, other in pool[i+1:]
                    if len(remove | other) <= budget and (x ^ y).bit_count() >= 12]
            answer = extend(rest, selected + [x], remove)
            if answer is not None:
                return answer
        return None
    return extend([(x, c) for x, c in candidates if len(c) <= budget], [], set())


def analyze(words):
    code = set(words)
    offset, space = span(code)
    pool = {x ^ offset for x in space if (x ^ offset).bit_count() == 15}
    conflicts = []
    for x in sorted(pool - code):
        bad = {y for y in code if (x ^ y).bit_count() < 12}
        conflicts.append((x, bad))
    # Every edge {x,y} has a unique nonzero difference x^y of weight <12.
    short = [z for z in space if 0 < z.bit_count() < 12]
    edges = sum((x ^ z) in pool for z in short for x in pool)
    if edges % 2:
        raise ArithmeticError("odd number of directed conflicts")
    tests = {}
    for k in range(4):
        answer = gain(conflicts, k)
        tests[k] = answer is not None
        if answer is not None:
            add, remove = answer
            # Recheck independently, keeping the actual words outside the report.
            new = (code - remove) | set(add)
            if len(new) <= len(code) or any((x ^ y).bit_count() < 12
                                             for x in new for y in new if x < y):
                raise ArithmeticError("invalid replacement")
            break
    return {
        "dimension": len(space).bit_length()-1,
        "minimum_nonzero_weight": min(z.bit_count() for z in space if z),
        "doubly_even": all(z.bit_count() % 4 == 0 for z in space),
        "weight_15_in_affine_span": len(pool),
        "incompatible_pairs_in_pool": edges // 2,
        "outside_code_conflict_counts": dict(sorted(Counter(len(v) for _, v in conflicts).items())),
        "gain_by_removal_budget": tests,
    }
