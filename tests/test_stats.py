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


def test_chapman_matches_hand_computation():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recapture"))
    from estimate import chapman
    # 299 and 206 found, 190 by both: (300 * 207) / 191 - 1
    assert abs(chapman(299, 206, 190) - (300 * 207 / 191 - 1)) < 1e-12
    # two detectors that always agree estimate exactly what they found
    assert abs(chapman(50, 50, 50) - 50) < 1e-12


def test_beta_binomial_marginal_is_a_probability():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models"))
    from category_rates import marginal
    # summing P(k | n=5) over k = 0..5 gives 1 once binomial coefficients are added back
    total = sum(math.comb(5, k) * math.exp(marginal(2.0, 3.0, [(k, 5)])) for k in range(6))
    assert abs(total - 1) < 1e-9
