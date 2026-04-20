from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass
class TraceEvent:
	timestamp: str
	event_type: str
	agent: str
	model: str | None
	payload: dict[str, Any]

	def to_dict(self) -> dict[str, Any]:
		return asdict(self)


class TraceCollector:
	def __init__(self) -> None:
		self.events: list[TraceEvent] = []

	def add(
		self,
		event_type: str,
		agent: str,
		model: str | None,
		payload: dict[str, Any] | None = None,
	) -> None:
		event = TraceEvent(
			timestamp=datetime.now(timezone.utc).isoformat(),
			event_type=event_type,
			agent=agent,
			model=model,
			payload=payload or {},
		)
		self.events.append(event)

	def as_dicts(self) -> list[dict[str, Any]]:
		return [event.to_dict() for event in self.events]

