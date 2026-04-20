from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class GraphDefinition:
	start: str
	terminals: dict[str, Any]
	nodes: dict[str, Any]


def build_graph(spec: dict[str, Any]) -> GraphDefinition:
	graph = spec.get("graph", {})
	return GraphDefinition(
		start=graph.get("start", "planner"),
		terminals=graph.get("terminals", {}),
		nodes=graph.get("nodes", {}),
	)

