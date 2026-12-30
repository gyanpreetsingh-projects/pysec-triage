import json
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from google.genai import errors
from app.cli import filter_by_severity, format_markdown_report

from app.reviewer import review_finding
from app.scanner import scan_target


def test_scan_missing_path():
    with pytest.raises(FileNotFoundError):
        scan_target("missing_file.py")


def test_scan_reads_bandit_json():
    payload = json.dumps(
        {
            "results": [
                {
                    "filename": "demo.py",
                    "line_number": 12,
                    "test_id": "B307",
                    "issue_severity": "MEDIUM",
                    "issue_text": "Use of eval detected.",
                    "code": "12 return eval(expr)\n",
                }
            ]
        }
    )
    fake_proc = SimpleNamespace(returncode=1, stdout=payload, stderr="")

    with patch("app.scanner.subprocess.run", return_value=fake_proc):
        findings = scan_target("samples/sample_code.py")

    assert len(findings) == 1
    assert findings[0]["rule"] == "B307"
    assert findings[0]["line"] == 12


def test_scan_raises_on_bandit_failure():
    fake_proc = SimpleNamespace(returncode=2, stdout="", stderr="bad option")

    with patch("app.scanner.subprocess.run", return_value=fake_proc):
        with pytest.raises(RuntimeError):
            scan_target("samples/sample_code.py")


def test_review_requires_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ValueError):
        review_finding({"rule": "B307"})


def test_review_parses_valid_json(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")
    reply = json.dumps(
        {
            "is_real_issue": True,
            "priority": "high",
            "reason": "eval executes arbitrary input.",
            "fix": "Use ast.literal_eval instead.",
        }
    )

    with patch("app.reviewer.genai.Client") as mock_client:
        mock_client.return_value.models.generate_content.return_value = SimpleNamespace(text=reply)
        result = review_finding({"rule": "B307", "message": "Use of eval"})

    assert result["is_real_issue"] is True
    assert result["priority"] == "high"


def test_review_handles_bad_json(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")

    with patch("app.reviewer.genai.Client") as mock_client:
        mock_client.return_value.models.generate_content.return_value = SimpleNamespace(text="not json")
        result = review_finding({"rule": "B307"})

    assert result["is_real_issue"] is None
    assert result["priority"] == "unknown"


def test_review_handles_api_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")
    err = errors.ServerError(503, {"error": {"message": "High demand"}}, None)

    with patch("app.reviewer.genai.Client") as mock_client:
        mock_client.return_value.models.generate_content.side_effect = err
        result = review_finding({"rule": "B307"})

    assert result["is_real_issue"] is None
    assert result["priority"] == "unknown"
    assert "503" in result["reason"]


def test_filter_by_severity():
    findings = [
        {"rule": "B311", "severity": "LOW"},
        {"rule": "B307", "severity": "MEDIUM"},
        {"rule": "B602", "severity": "HIGH"},
    ]
    kept = filter_by_severity(findings, "MEDIUM")
    assert [f["rule"] for f in kept] == ["B307", "B602"]


def test_format_markdown_report_escapes_pipes():
    results = [
        {
            "finding": {"file": "demo.py", "line": 4, "rule": "B307", "severity": "MEDIUM", "message": "eval"},
            "review": {"is_real_issue": True, "priority": "high", "reason": "Avoid eval | use ast"},
        }
    ]
    md = format_markdown_report(results)
    assert "| B307 | demo.py:4 | MEDIUM | True | high | Avoid eval \\| use ast |" in md