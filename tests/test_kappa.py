from evals.judge_agreement import cohens_kappa


def test_kappa_known_example():
    a = [True] * 9 + [False] * 6
    b = [True] * 8 + [False] * 1 + [True] * 4 + [False] * 2
    assert round(cohens_kappa(a, b), 2) == 0.24


def test_kappa_perfect_agreement_with_ints():
    assert cohens_kappa([1, 1, 0, 0], [1, 1, 0, 0]) == 1.0


def test_kappa_empty_raises():
    import pytest

    with pytest.raises(ValueError):
        cohens_kappa([], [])
