from __future__ import annotations

from typing import Any


def build_input(
	research_data: dict[str, dict[str, Any]],
	previous_feedback: dict[str, Any] | None = None,
) -> dict[str, Any]:
	if not isinstance(research_data, dict):
		raise ValueError("critic input research_data must be a dictionary")
	return {
		"research_data": research_data,
		"previous_feedback": previous_feedback or {},
	}

