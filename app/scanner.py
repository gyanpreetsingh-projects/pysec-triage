import json
import subprocess
import sys
from pathlib import Path


def scan_target(path: str) -> list[dict]:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {path}")

    proc = subprocess.run(
        [sys.executable, "-m", "bandit", "-r", "-f", "json", "-q", str(target)],
        capture_output=True,
        text=True,
    )

    if proc.returncode not in (0, 1):
        raise RuntimeError(proc.stderr.strip() or "Bandit failed to run.")

    raw = json.loads(proc.stdout or "{}")
    items = []

    for row in raw.get("results", []):
        items.append(
            {
                "file": row["filename"],
                "line": row["line_number"],
                "rule": row["test_id"],
                "severity": row["issue_severity"],
                "message": row["issue_text"],
                "snippet": row["code"].strip(),
            }
        )

    return items
