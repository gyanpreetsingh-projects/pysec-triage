from samples.sample_code import cache_key_for, run_math


def test_cache_key_stays_same():
    assert cache_key_for("item-1") == cache_key_for("item-1")


def test_run_math_adds_numbers():
    assert run_math("10 + 5") == 15
