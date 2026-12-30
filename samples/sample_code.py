import hashlib
import pickle
import random
import subprocess


def build_user_query(username: str) -> str:
    # Real risk: string formatting inside SQL (Bandit B608)
    return f"SELECT id, email FROM users WHERE username = '{username}'"


def cache_key_for(value: str) -> str:
    # Likely false positive: non-security cache key (Bandit B324)
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def run_math(expr: str):
    # Real risk: eval on untrusted input (Bandit B307)
    return eval(expr)


def load_session_blob(data: bytes):
    # Real risk: unsafe deserialization (Bandit B301)
    return pickle.loads(data)


def run_shell_command(command: str):
    # Real risk: shell injection via shell=True (Bandit B602)
    return subprocess.run(command, shell=True, check=False)


def generate_reset_code() -> int:
    # Real risk: non-cryptographic RNG used for a security code (Bandit B311)
    return random.randint(100000, 999999)

