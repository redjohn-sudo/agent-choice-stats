"""Unit checks on the statistics, independent of the data."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis"))


def sign_test(a, b):
    n = a + b
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(max(a, b), n + 1)) / 2 ** n)


def test_sign_test_tie_is_one():
    assert sign_test(10, 10) == 1.0


def test_sign_test_known_value():
    # 9 vs 1: two-sided exact p = 2 * (C(10,9) + C(10,10)) / 1024
    assert sign_test(9, 1) == 2 * 11 / 1024


def test_no_winner_when_nothing_changed():
    """The core promise: on a true tie with independent runs, a fixed-size sign test names a winner about 5% of the time."""
    import random
    rng = random.Random(0)
    wins = 0
    for _ in range(4000):
        a = sum(rng.random() < .5 for _ in range(200))
        wins += sign_test(a, 200 - a) < .05
    assert 0.03 < wins / 4000 < 0.07
