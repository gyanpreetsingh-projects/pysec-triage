import argparse
import json
from pathlib import Path
from dotenv import load_dotenv

from app.reviewer import DEFAULT_MODEL, review_finding
from app.scanner import scan_target


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Scan Python code with Bandit and review with Gemini.")
    parser.add_argument("target", help="Python file or folder to scan")
    parser.add_argument("--scan-only", action="store_true", help="Run Bandit without calling Gemini")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model ID (default: {DEFAULT_MODEL})")
    parser.add_argument("--out", help="Optional path to save JSON output")
    args = parser.parse_args()

    findings = scan_target(args.target)
    print(f"Found {len(findings)} finding(s) in {args.target}.\n")

    results = []
    for finding in findings:
        record = {"finding": finding}
        print(f"[{finding['rule']}] {finding['file']}:{finding['line']} ({finding['severity']})")
        print(f"  Issue: {finding['message']}")

        if not args.scan_only:
            review = review_finding(finding, model=args.model)
            record["review"] = review
            print(f"  Real issue?: {review.get('is_real_issue')} | Priority: {review.get('priority')}")
            print(f"  Reason: {review.get('reason')}")

        print()
        results.append(record)

    if args.out:
        Path(args.out).write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"Saved report to {args.out}")


if __name__ == "__main__":
    main()

