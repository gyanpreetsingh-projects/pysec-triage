import pickle
from samples.sample_code import (
    cache_key_for,
    generate_reset_code,
    load_session_blob,
    run_math,
)


def test_cache_key_stays_same():
    assert cache_key_for("item-1") == cache_key_for("item-1")


def test_run_math_adds_numbers():
    assert run_math("10 + 5") == 15


def test_load_session_blob_roundtrip():
    raw = pickle.dumps({"user": "demo"})
    assert load_session_blob(raw) == {"user": "demo"}


def test_generate_reset_code_is_six_digits():
    code = generate_reset_code()
    assert 100000 <= code <= 999999