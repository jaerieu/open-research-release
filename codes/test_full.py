"""Bounded exchanges tested against direct exhaustive subset enumeration."""
from itertools import combinations
from math import comb
from pathlib import Path
import json
import random
import unittest

from full import connected_pools
from seed527 import build, serialize, times
from structure import rm25
from verify import check


ROOT = Path(__file__).parent


def direct(blockers, limit):
    for count in range(2, min(len(blockers), limit + 1) + 1):
        for words in combinations(blockers, count):
            union = set().union(*(blockers[x] for x in words))
            if len(union) < count and all((x & y).bit_count() <= 9
                                          for x, y in combinations(words, 2)):
                return True
    return False


class FullChecks(unittest.TestCase):
    def test_small_random_cases(self):
        rng = random.Random(321215)
        for _ in range(100):
            blockers = {}
            for i in range(9):
                word = sum(1 << x for x in rng.sample(range(32), 15))
                blockers[word] = tuple(sorted(rng.sample(range(7), rng.randint(1, 4))))
            out = connected_pools(blockers, 4)
            for k in range(1, 5):
                self.assertEqual(any(out[j]['gain'] for j in range(1, k + 1)),
                                 direct(blockers, k))

    def test_union_missing_from_single_sets(self):
        # All four compatible candidates jointly remove three distinct words.
        words = build()[:4]
        blockers = dict(zip(words, [(0,), (0, 1), (1, 2), (2,)]))
        out = connected_pools(blockers, 3)
        self.assertFalse(out[1]['gain'] or out[2]['gain'])
        self.assertTrue(out[3]['gain'])

    def test_incompatible_pair(self):
        word = (1 << 15) - 1
        out = connected_pools({word: (0,), word << 1: (0,)}, 1)
        self.assertEqual(out[1]['oversubscribed'], 1)
        self.assertFalse(out[1]['gain'])

    def test_empty_requires_separate_scan(self):
        with self.assertRaises(ValueError):
            connected_pools({42: ()}, 1)

    def test_field_and_reference_seed(self):
        for a in range(1, 32):
            self.assertEqual({times(a, b) for b in range(32)}, set(range(32)))
        words = build()
        rm = {x ^ 1 for x in rm25() if (x ^ 1).bit_count() == 15}
        self.assertEqual(len(rm), 18259)
        self.assertTrue(set(words) <= rm)
        expected = json.loads((ROOT / 'full-results.json').read_bytes())['independent527']
        self.assertEqual(json.loads(json.dumps(check(serialize(words), 527))), expected)

    def test_published_counts(self):
        report = json.loads((ROOT / 'full-results.json').read_bytes())
        self.assertEqual(report['universe'], comb(32, 15))
        h = report['public646H']
        self.assertEqual(sum(h['hist']) + h['ge7'] + 646, report['universe'])
        self.assertEqual(sum(h['difference_weights'].values()), 1 << 16)
        self.assertEqual(h['hist'][0], 0)
        self.assertEqual(set(h['connected']), set('123456'))
        for k, group in h['connected'].items():
            self.assertFalse(group['gain'])
            self.assertEqual(group['oversubscribed'], len(group['details']))
            for d in group['details']:
                self.assertEqual(len(d['blocker_rows']), int(k))
                self.assertLessEqual(d['compatible'], int(k))
                self.assertGreater(d['available'], int(k))
        for row in json.loads((ROOT / 'structure.json').read_bytes()).values():
            self.assertEqual(row['all_pairs'], comb(row['vertices'], 2))
            self.assertEqual(row['conflicts'], sum(row['conflicts_by_weight'].values()))


if __name__ == '__main__':
    unittest.main()
