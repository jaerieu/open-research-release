"""Does the random abstention test measure answer repair? Synthetic data only."""
import json
from fractions import Fraction
from math import comb
from types import SimpleNamespace


def outcomes(change):
    # Among 96 items there are 20 baseline errors. 8 errors are withheld.
    # Change only the correctness of a NON-withheld item.
    assert change in {-1, 0, 1}
    for i in range(96):
        before = i >= 20
        after = before
        if change == 1 and i == 8:
            after = True
        if change == -1 and i == 20:
            after = False
        yield SimpleNamespace(abstained=i < 8, baseline_is_correct=before,
                              post_intervention_is_correct=after)


def experiment():
    rows = []
    for change in (-1, 0, 1):
        xs = list(outcomes(change))
        errors = sum(not x.baseline_is_correct for x in xs)
        abst = sum(x.abstained for x in xs)
        hits = sum(x.abstained and not x.baseline_is_correct for x in xs)
        keep = [x for x in xs if not x.abstained]
        net = sum(int(x.post_intervention_is_correct) - int(x.baseline_is_correct) for x in keep)
        # All eight abstentions hit errors. The upper tail is one point.
        assert hits == abst == 8 and errors == 20
        p = Fraction(comb(errors, abst), comb(len(xs), abst))
        assert net == change and p < Fraction(1, 20)
        rows.append(dict(n=len(xs), coverage=len(keep) / len(xs), net_recovery=net,
                         error_selection_p=float(p), exact_p=str(p)))
    return rows


if __name__ == '__main__':
    print(json.dumps(experiment(), indent=2))
