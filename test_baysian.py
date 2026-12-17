from route_engine import ATTACK_NETWORK

EXPECTED_ATTACK_PROBABILITY = 0.34


def test_probability_update():
    with_intent = ATTACK_NETWORK.ask(
        "AttackOccurred", {"AttackIntent": True}
    )[True]
    without_intent = ATTACK_NETWORK.ask(
        "AttackOccurred", {"AttackIntent": False}
    )[True]

    assert round(with_intent, 2) == 0.90, (
        f"Expected 0.90 given intent, got {with_intent}"
    )
    assert round(without_intent, 2) == 0.10, (
        f"Expected 0.10 without intent, got {without_intent}"
    )
    print(
        "PASS: attack probability given intent is "
        f"{with_intent:.2f}; without intent it is {without_intent:.2f}"
    )


def test_marginal_attack_probability():
    actual = ATTACK_NETWORK.ask("AttackOccurred")[True]

    assert actual == EXPECTED_ATTACK_PROBABILITY, (
        f"Expected {EXPECTED_ATTACK_PROBABILITY}, got {actual}"
    )
    print(f"PASS: marginal attack probability is {actual:.2f}")


if __name__ == "__main__":
    test_probability_update()
    test_marginal_attack_probability()
