from __future__ import annotations

import json
from typing import Any, Callable

from agents.researcher.input_builder import build_input
from agents.researcher.output_parser import parse_output
from core.openrouter_client import OpenRouterClient
from prompts.renderer import PromptRenderer
from tools.web_search import WebSearchTool


class ResearcherAgent:
	def __init__(
		self,
		search_tool: WebSearchTool | None = None,
		llm_client: OpenRouterClient | None = None,
		prompt_renderer: PromptRenderer | None = None,
		model: str | None = None,
		trace_callback: Callable[[dict[str, Any]], None] | None = None,
	) -> None:
		self.search_tool = search_tool or WebSearchTool()
		self.llm_client = llm_client
		self.prompt_renderer = prompt_renderer or PromptRenderer()
		self.model = model
		self.trace_callback = trace_callback

	def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
		if self.trace_callback:
			self.trace_callback(
				{
					"event_type": event_type,
					"agent": "researcher",
					"model": self.model,
					"payload": payload,
				}
			)

	def run(self, subtopic: str, cycle: int) -> dict[str, object]:
		if not self.llm_client or not self.llm_client.enabled:
			raise RuntimeError("Researcher requires OpenRouter API configuration")

		payload = build_input(subtopic=subtopic, cycle=cycle)
		topic = str(payload["subtopic"])
		cycle_num = int(payload["cycle"])

		sources = self.search_tool.run(topic, max_results=3)
		self._emit("tool_output", {"sources": sources, "subtopic": topic, "cycle": cycle_num})
		prompt = self.prompt_renderer.render(
			"researcher.j2",
			subtopic=topic,
			cycle=cycle_num,
			sources_json=json.dumps(sources, ensure_ascii=True),
		)
		self._emit("prompt_sent", {"prompt": prompt})
		result = self.llm_client.chat_json_with_meta(prompt=prompt, model=self.model)
		self._emit(
			"prompt_received",
			{
				"raw_response": result.raw_content,
				"parsed_json": result.parsed_json,
			},
		)
		return parse_output(result.parsed_json)

