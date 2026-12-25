"""Rational certificate for the Delsarte upper bound. See README.md."""

from fractions import Fraction
from math import comb, perm
import json


def q(k, t):
    numerator = sum((-1)**r * comb(k, r) * perm(15-t, k-r) *
                    perm(17-t, k-r) * perm(t, r)**2
                    for r in range(k+1))
    return Fraction(numerator, perm(15, k) * perm(17, k))


def certificate(weights=(78353, 504832, 1840896, 3546200, 3947944)):
    if any(a < 0 for a in weights):
        raise ValueError("negative multiplier")

    def f(t):
        return 1 + sum(Fraction(a, 3951) * q(k, t)
                       for k, a in enumerate(weights, 1))

    off_diagonal = {2*t: f(t) for t in range(6, 16)}
    if max(off_diagonal.values()) > 0:
        raise ValueError("positive coefficient at an allowed distance")
    diagonal = f(0)
    return {"diagonal": str(diagonal), "upper_bound": int(diagonal),
            "off_diagonal": {d: str(a) for d, a in off_diagonal.items()}}


if __name__ == "__main__":
    print(json.dumps(certificate(), indent=2))
