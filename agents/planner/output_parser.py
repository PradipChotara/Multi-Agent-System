from __future__ import annotations

from typing import Any


def parse_output(raw: dict[str, Any]) -> dict[str, list[str]]:
	if "subtopics" not in raw:
		raise ValueError("planner output missing subtopics")

	value = raw["subtopics"]
	if not isinstance(value, list):
		raise ValueError("planner subtopics must be a list")

	subtopics = [str(item).strip() for item in value if str(item).strip()]
	if len(subtopics) < 2:
		raise ValueError("planner must return at least 2 subtopics")
	if len(subtopics) > 10:
		subtopics = subtopics[:10]

	return {"subtopics": subtopics}

