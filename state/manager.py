from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

from state.schema import WorkflowState


class StateManager:
	def init_state(self, query: str) -> WorkflowState:
		return WorkflowState(query=query)

	def to_dict(self, state: WorkflowState) -> dict[str, Any]:
		return asdict(state)

	def append_error(
		self,
		state: WorkflowState,
		agent: str,
		message: str,
		subtopic: str | None = None,
	) -> None:
		error: dict[str, Any] = {
			"agent": agent,
			"message": message,
			"timestamp": datetime.now(timezone.utc).isoformat(),
		}
		if subtopic:
			error["subtopic"] = subtopic
		state.errors.append(error)

	def upsert_research_data(
		self,
		state: WorkflowState,
		subtopic: str,
		notes: str,
		sources: list[dict[str, str]],
		cycle: int,
	) -> None:
		state.research_data[subtopic] = {
			"notes": notes,
			"sources": sources,
			"researched_at": datetime.now(timezone.utc).isoformat(),
			"cycle": cycle,
		}
		per_subtopic = state.retry_counts.setdefault("per_subtopic", {})
		per_subtopic[subtopic] = int(per_subtopic.get(subtopic, 0)) + 1

