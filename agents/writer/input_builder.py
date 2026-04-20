from __future__ import annotations

from typing import Any


def build_input(
	query: str,
	research_data: dict[str, dict[str, Any]],
	critic_feedback: dict[str, Any],
) -> dict[str, Any]:
	if not query.strip():
		raise ValueError("writer query must not be empty")
	return {
		"query": query.strip(),
		"research_data": research_data,
		"critic_feedback": critic_feedback,
	}

