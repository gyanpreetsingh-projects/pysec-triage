import json
import os
from google import genai
from google.genai import errors, types

DEFAULT_MODEL = "gemini-helium"


def _clean_json(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        cleaned = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
    return cleaned.strip()


def review_finding(finding: dict, model: str = DEFAULT_MODEL) -> dict:
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("Missing GEMINI_API_KEY. Add it to your .env file.")

    prompt = (
        "Review this Bandit static analysis finding from a Python file. "
        "Return a JSON object with exactly four keys: "
        "is_real_issue (boolean), priority (low|medium|high), "
        "reason (one short sentence), and fix (short Python example).\n\n"
        f"{json.dumps(finding)}"
    )

    client = genai.Client()
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except errors.APIError as exc:
        return {
            "is_real_issue": None,
            "priority": "unknown",
            "reason": f"API error ({exc.code}): {exc.message or 'Request failed.'}",
            "fix": "",
        }

    text = _clean_json(response.text or "")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "is_real_issue": None,
            "priority": "unknown",
            "reason": "Could not parse model response as JSON.",
            "fix": text,
        }