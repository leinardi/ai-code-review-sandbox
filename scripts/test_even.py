import even


def test_even() -> None:
    assert even.is_even(2)
    assert even.is_even(0)
    assert not even.is_even(-3)
