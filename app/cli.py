import argparse
import json
from pathlib import Path
from dotenv import load_dotenv

from app.reviewer import DEFAULT_MODEL, review_finding
from app.scanner import scan_target

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}


def filter_by_severity(findings: list[dict], min_severity: str) -> list[dict]:
    threshold = SEVERITY_RANK[min_severity.upper()]
    return [f for f in findings if SEVERITY_RANK.get(f["severity"].upper(), 0) >= threshold]


def _escape_cell(value: object) -> str:
    return str(value).replace("\n", " ").replace("|", "\\|").strip()


def format_markdown_report(results: list[dict]) -> str:
    lines = [
        "| Rule | Location | Severity | Real Issue? | Priority | Reason |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for record in results:
        finding = record["finding"]
        review = record.get("review") or {}
        location = f"{finding['file']}:{finding['line']}"
        real_issue = review.get("is_real_issue", "skipped")
        priority = review.get("priority", "-")
        reason = review.get("reason", finding["message"])
        lines.append(
            f"| {_escape_cell(finding['rule'])} "
            f"| {_escape_cell(location)} "
            f"| {_escape_cell(finding['severity'])} "
            f"| {_escape_cell(real_issue)} "
            f"| {_escape_cell(priority)} "
            f"| {_escape_cell(reason)} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Scan Python code with Bandit and review with Gemini.")
    parser.add_argument("target", help="Python file or folder to scan")
    parser.add_argument("--scan-only", action="store_true", help="Run Bandit without calling Gemini")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model ID (default: {DEFAULT_MODEL})")
    parser.add_argument(
        "--min-severity",
        type=str.upper,
        choices=["LOW", "MEDIUM", "HIGH"],
        default="LOW",
        help="Minimum Bandit severity to include (default: LOW)",
    )
    parser.add_argument("--out", help="Optional path to save JSON output")
    parser.add_argument("--markdown", help="Optional path to save Markdown report")
    args = parser.parse_args()

    all_findings = scan_target(args.target)
    findings = filter_by_severity(all_findings, args.min_severity)
    print(f"Found {len(all_findings)} finding(s) in {args.target}; showing {len(findings)} ({args.min_severity}+).\n")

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
        print(f"Saved JSON report to {args.out}")

    if args.markdown:
        Path(args.markdown).write_text(format_markdown_report(results), encoding="utf-8")
        print(f"Saved Markdown report to {args.markdown}")


if __name__ == "__main__":
    main()