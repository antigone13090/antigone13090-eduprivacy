import math
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction

import pytest

from backend import privacy as p


@pytest.fixture
def state(tmp_path):
    p.initialize_ledger(tmp_path)
    return tmp_path


def test_exact_laplace_probability_bound_and_variance():
    rng = random.Random(1837)
    eps = Fraction(1)
    draws = [p._laplace(0, 1, eps, rng.randrange) for _ in range(40000)]
    counts = Counter(draws)
    # q=1/2, E|Z|=2q/(1-q²) et P(Z=0)=(1-q)/(1+q).
    assert abs(sum(map(abs, draws)) / len(draws) - 4/3) < 0.035
    assert abs(counts[0] / len(draws) - 1/3) < 0.015
    assert 1.8 < counts[0] / counts[1] < 2.2
    for delta in [1, 2, 6, 110, 2000]:
        assert delta * math.log1p(1 / delta) <= 1


def test_exact_exponential_distribution_and_bound():
    distributions = []
    eps = Fraction(1, 2)
    span = len(p.LEVELS) - 1
    q = Fraction(2 * span) / (2 * span + eps)
    for x in range(len(p.LEVELS)):
        weights = [q ** abs(x-y) for y in range(len(p.LEVELS))]
        distributions.append([float(w / sum(weights)) for w in weights])
    for x, dist in enumerate(distributions):
        for x2, dist2 in enumerate(distributions):
            for prob, prob2 in zip(dist, dist2):
                assert math.log(prob/prob2) <= float(eps) * abs(x-x2) / span + 1e-14
    rng = random.Random(901)
    freq = Counter(p._ordinal(0, eps, rng.randrange) for _ in range(20000))
    for label, prob in zip(p.LEVELS, distributions[0]):
        assert abs(freq[label]/20000-prob) < 0.014


def test_ledger_concurrent_and_cannot_reinitialize(state):
    def debit(_):
        try:
            p._debit(state, 4)
            return True
        except p.PrivacyError:
            return False
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(debit, range(12))) == 4
    p.initialize_ledger(state)
    assert p.budget_remaining(state) == 0
    with pytest.raises(p.PrivacyError):
        p.aggregate([[15]] * 10, "mean", state)


def test_damaged_and_missing_register_fail_closed(state):
    (state / "registre-v1" / "ledger.db").write_bytes(b"corrompu")
    with pytest.raises(p.PrivacyError):
        p.protect_attributes([("AGE", "18 ans")], state)
    (state / "registre-v1" / "ledger.db").unlink()
    with pytest.raises(p.PrivacyError):
        p.initialize_ledger(state)
    assert not (state / "registre-v1" / "ledger.db").exists()


def test_attributes_temporal_order_fixed_domain_and_mask(state):
    pairs = [("ELEVE", "Élève fictif"), ("DATE", "24/08/2010"), ("NAISSANCE", "01/01/2004"),
             ("AGE", "16 ans"), ("CLASSE", "2nde C"), ("DUREE", "12 jours"), ("DATE", "31/02/2010")]
    out = p.protect_attributes(pairs, state)
    assert out[0] == out[-1] == "[MASQUÉ]"
    months = [tuple(reversed(value.split("/"))) for value in out[1:3]]
    assert months[0] >= months[1]
    assert out[3].endswith(" ans") and out[4] in p.LEVELS and out[5].endswith(" jours")
    assert p.budget_remaining(state) == 3


def test_statistics_credit_and_rows_unchanged(state):
    grades = [[10+i/10] for i in range(20)]
    original = [row.copy() for row in grades]
    for query in ["histogram", "pass_rate", "mean", "trend"]:
        rows = [row*2 for row in grades] if query == "trend" else grades
        result = p.aggregate(rows, query, state, epsilon=0.25)
        assert len(result["values"]) == len(result["labels"])
        assert result["epsilon"] == .25
    assert p.budget_remaining(state) == 3 and original == grades
    assert p._grade("9,999") == (1000, False, 1)


@pytest.mark.parametrize(("rows","query"), [
    ([[1]]*9, "mean"), ([[float("nan")]]*10, "mean"), ([[22]]*10, "mean"),
    ([[10]]*10, "trend"), ([[10,12]]*10, "mean"), ([[10]]*10, "nom"),
])
def test_invalid_requests_preserve_budget(state, rows, query):
    with pytest.raises(p.PrivacyError):
        p.aggregate(rows, query, state)
    assert p.budget_remaining(state) == 4


def test_release_budget_charged_on_identical_input(state):
    for _ in range(2):
        p.aggregate([[10]]*10, "mean", state, 2)
    with pytest.raises(p.PrivacyError):
        p.aggregate([[10]]*10, "mean", state)


def test_invalid_epsilon_cannot_spend_credit(state):
    for value in ["1e999999999", True, {}, [], None]:
        with pytest.raises(p.PrivacyError):
            p.aggregate([[10]]*10, "mean", state, value)
    assert p.budget_remaining(state) == 4


def test_attribute_normalization_and_limit(state):
    assert p._attribute("DUREE", "2 semaines") == ("DUREE", 14)
    assert p._attribute("DUREE", "36 heures") == ("DUREE", 2)
    assert p._attribute("AGE", "7,5 ans") is None
    assert p._date_month("1er août 2011") == p._date_month("2011-08-01")
    outputs = p.protect_attributes([("CLASSE", "2nde C")]*9, state)
    assert all(value in p.LEVELS for value in outputs[:8]) and outputs[-1] == "[MASQUÉ]"
