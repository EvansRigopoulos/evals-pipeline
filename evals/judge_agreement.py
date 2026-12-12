def cohens_kappa(a: list[bool], b: list[bool]) -> float:
    if not a or not b or len(a) != len(b):
        raise ValueError("need two non-empty lists of equal length")

    agree = sum(1 for x, y in zip(a, b, strict=False) if x == y)
    observed = agree / len(a)
    true_in_a = sum(1 for x in a if x)
    true_in_b = sum(1 for x in b if x)

    pA = true_in_a / len(a)
    pB = true_in_b / len(b)

    chance = pA * pB + ((1 - pA) * (1 - pB))
    if chance < 1:
        kappa = (observed - chance) / (1 - chance)
        return kappa
    else:
        return 1.0
