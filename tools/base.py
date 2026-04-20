from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseTool(ABC):
	name: str

	@abstractmethod
	def run(self, query: str, **kwargs: Any) -> Any:
		raise NotImplementedError


class SearchProvider(ABC):
	name: str

	@abstractmethod
	def search(self, query: str, max_results: int = 5) -> list[dict[str, str]]:
		raise NotImplementedError

