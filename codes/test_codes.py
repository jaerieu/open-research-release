import itertools
import random
import unittest
from fractions import Fraction

from audit import upper_in_pool
from neighborhood import analyze, gain, span
from upper import certificate, q
from verify import check


def as_bytes(words, spec="08X"):
    return ("\n".join(format(x, spec) for x in words) + "\n").encode("ascii")


class TestWitness(unittest.TestCase):
    x = (1 << 15) - 1
    y = x << 6
    z = x << 15
    raw = as_bytes([x, y, z])

    def test_boundary(self):
        result = check(self.raw, 3)
        self.assertEqual(result["distance_histogram"], {12: 1, 18: 1, 30: 1})
        self.assertEqual(result["unordered_pairs"], 3)

    def test_permutation_and_formats(self):
        a = check(self.raw, 3)
        b = check(b"$BASE=16\r\n" + self.raw.replace(b"\n", b"\r\n").lower(), 3)
        c = check(as_bytes([self.y, self.z, self.x], "032b")[:-1], 3, True)
        for actual in (b, c):
            self.assertEqual(a["sorted_u32be_sha256"], actual["sorted_u32be_sha256"])
            self.assertNotEqual(a["sha256"], actual["sha256"])

    def test_distance_violation_is_last_pair(self):
        with self.assertRaisesRegex(ValueError, "distance 10 at words 2, 3"):
            check(as_bytes([self.z, self.x, self.x << 5]), 3)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            check(as_bytes([self.x, self.x]).lower(), 2)

    def test_weight(self):
        with self.assertRaisesRegex(ValueError, "weight"):
            check(as_bytes([self.x, self.y ^ 1]), 2)

    def test_count(self):
        for count in (0, 1, 2, 646, 2512):
            with self.assertRaises(ValueError):
                check(self.raw, count)

    def test_format(self):
        for data in (b"0007FFF", b"000007FFF", b"0x007FFF", b"00007FFF ", b"+0007FFF",
                     b"0_007FFF", b"0000\r7FFF", b"00007FFF\v", b"00007FFF\xff", b""):
            with self.subTest(data=data), self.assertRaises(ValueError):
                check(data + b"\n" + as_bytes([self.z]), 2)
        with self.assertRaises(ValueError):
            check(self.raw + b"\n", 3)
        with self.assertRaises(ValueError):
            check(self.raw, 3, True)
        with self.assertRaises(ValueError):
            check(b"$BASE=2\n" + self.raw, 3)
        with self.assertRaises(ValueError):
            check(b"2" + as_bytes([self.x, self.y], "032b")[1:], 2, True)


class TestBounds(unittest.TestCase):
    def test_certificate(self):
        result = certificate()
        self.assertEqual(result["diagonal"], "1102464/439")
        self.assertEqual(result["upper_bound"], 2511)
        self.assertEqual(set(result["off_diagonal"]), set(range(12, 31, 2)))
        for t in range(16):
            self.assertEqual(q(1, t), 1 - Fraction(32*t, 15*17))
        for k in range(1, 16):
            self.assertEqual(q(k, 0), 1)

    def test_bad_certificate(self):
        for coeffs in ((-1,), (0,), (1, 1, 1)):
            with self.assertRaises(ValueError):
                certificate(coeffs)

    def test_span(self):
        x = (1 << 15) - 1
        a = analyze((x, x << 6))
        self.assertEqual(a["dimension"], 1)
        self.assertEqual(a["weight_15_in_affine_span"], 2)
        self.assertEqual(a["minimum_nonzero_weight"], 12)
        self.assertFalse(any(a["gain_by_removal_budget"].values()))
        with self.assertRaises(ValueError):
            span([0] + [1 << k for k in range(17)])

    def test_induced_pool_upper(self):
        x = (1 << 15) - 1
        y, z = x << 6, x << 12
        with self.assertRaises(ArithmeticError):
            upper_in_pool({x, y, z})
        self.assertEqual(upper_in_pool({x, y, z, x ^ y ^ z})["upper_in_pool"], 4)

    def test_local_gain(self):
        x = (1 << 15) - 1
        self.assertIsNotNone(gain([(x, set())], 0))
        self.assertIsNotNone(gain([(x, {1}), (x << 6, {1})], 1))
        self.assertIsNone(gain([(x, {1}), (x << 5, {1})], 1))
        self.assertIsNone(gain([(x, {1}), (x << 6, {2})], 1))

    def test_compare_bruteforce(self):
        rng = random.Random(222)
        for _ in range(40):
            words = rng.sample(range(2**24), 10)
            edges = {v: set(rng.sample(range(5), rng.randrange(4))) for v in words}
            for k in range(4):
                ok = any(len(set.union(*(edges[x] for x in group))) <= k and
                         all((x ^ y).bit_count() >= 12 for x, y in itertools.combinations(group, 2))
                         for group in itertools.combinations(words, k+1))
                self.assertEqual(gain(list(edges.items()), k) is not None, ok)


if __name__ == "__main__":
    unittest.main()
