import hashlib


def build_user_query(username: str) -> str:
    # Real risk: string formatting inside SQL (Bandit B608)
    return f"SELECT id, email FROM users WHERE username = '{username}'"


def cache_key_for(value: str) -> str:
    # Likely false positive: non-security cache key (Bandit B324)
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def run_math(expr: str):
    # Real risk: eval on untrusted input (Bandit B307)
    return eval(expr)

