from __future__ import annotations

from typing import Any


def parse_output(raw: dict[str, Any]) -> dict[str, str]:
	report = str(raw.get("final_report", "")).strip()
	if len(report) < 200:
		raise ValueError("writer final_report must be at least 200 characters")
	if len(report) > 50000:
		report = report[:50000]
	return {"final_report": report}

