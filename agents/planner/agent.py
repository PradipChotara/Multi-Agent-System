from __future__ import annotations

from typing import Any, Callable

from agents.planner.input_builder import build_input
from agents.planner.output_parser import parse_output
from core.openrouter_client import OpenRouterClient
from prompts.renderer import PromptRenderer


class PlannerAgent:
	def __init__(
		self,
		llm_client: OpenRouterClient | None = None,
		prompt_renderer: PromptRenderer | None = None,
		model: str | None = None,
		trace_callback: Callable[[dict[str, Any]], None] | None = None,
	) -> None:
		self.llm_client = llm_client
		self.prompt_renderer = prompt_renderer or PromptRenderer()
		self.model = model
		self.trace_callback = trace_callback

	def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
		if self.trace_callback:
			self.trace_callback(
				{
					"event_type": event_type,
					"agent": "planner",
					"model": self.model,
					"payload": payload,
				}
			)

	def run(self, query: str) -> dict[str, list[str]]:
		if not self.llm_client or not self.llm_client.enabled:
			raise RuntimeError("Planner requires OpenRouter API configuration")

		payload = build_input(query)
		query_text = payload["query"]
		prompt = self.prompt_renderer.render("planner.j2", query=query_text)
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

