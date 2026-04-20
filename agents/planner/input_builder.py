from __future__ import annotations


def build_input(query: str) -> dict[str, str]:
	query_clean = query.strip()
	if not query_clean:
		raise ValueError("planner input query must not be empty")
	return {"query": query_clean}

