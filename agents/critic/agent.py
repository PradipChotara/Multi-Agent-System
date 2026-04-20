from __future__ import annotations

import json
from typing import Any, Callable

from agents.critic.input_builder import build_input
from agents.critic.output_parser import parse_output
from core.openrouter_client import OpenRouterClient
from prompts.renderer import PromptRenderer


class CriticAgent:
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
					"agent": "critic",
					"model": self.model,
					"payload": payload,
				}
			)

	def run(
		self,
		research_data: dict[str, dict[str, Any]],
		previous_feedback: dict[str, Any] | None = None,
	) -> dict[str, Any]:
		if not self.llm_client or not self.llm_client.enabled:
			raise RuntimeError("Critic requires OpenRouter API configuration")

		payload = build_input(
			research_data=research_data,
			previous_feedback=previous_feedback,
		)
		research_map = payload["research_data"]
		prev_feedback = payload["previous_feedback"]
		prompt = self.prompt_renderer.render(
			"critic.j2",
			research_data_json=json.dumps(research_map, ensure_ascii=True),
			previous_feedback_json=json.dumps(prev_feedback, ensure_ascii=True),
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

