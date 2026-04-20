from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class WorkflowState:
	query: str
	status: str = "planning"
	subtopics: list[str] = field(default_factory=list)
	research_data: dict[str, dict[str, Any]] = field(default_factory=dict)
	critic_feedback: dict[str, Any] = field(
		default_factory=lambda: {
			"score": 0.0,
			"issues": [],
			"needs_retry": False,
			"weak_subtopics": [],
		}
	)
	retry_counts: dict[str, Any] = field(
		default_factory=lambda: {
			"critic_loop": 0,
			"per_subtopic": {},
		}
	)
	final_report: str | None = None
	errors: list[dict[str, Any]] = field(default_factory=list)

	def to_dict(self) -> dict[str, Any]:
		payload: dict[str, Any] = {
			"query": self.query,
			"status": self.status,
			"subtopics": self.subtopics,
			"research_data": self.research_data,
			"critic_feedback": self.critic_feedback,
			"retry_counts": self.retry_counts,
			"errors": self.errors,
		}
		if self.final_report is not None:
			payload["final_report"] = self.final_report
		return payload

