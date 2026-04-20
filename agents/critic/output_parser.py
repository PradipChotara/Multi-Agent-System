from __future__ import annotations

from typing import Any


def parse_output(raw: dict[str, Any]) -> dict[str, Any]:
	try:
		score = float(raw.get("score", 0.0))
	except (TypeError, ValueError) as exc:
		raise ValueError("critic score must be numeric") from exc

	score = max(0.0, min(1.0, score))

	issues_raw = raw.get("issues", [])
	issues = [str(item) for item in issues_raw] if isinstance(issues_raw, list) else []

	needs_retry = bool(raw.get("needs_retry", False))
	weak_raw = raw.get("weak_subtopics", [])
	weak_subtopics = [str(item) for item in weak_raw] if isinstance(weak_raw, list) else []

	return {
		"score": round(score, 2),
		"issues": issues,
		"needs_retry": needs_retry,
		"weak_subtopics": weak_subtopics,
	}

