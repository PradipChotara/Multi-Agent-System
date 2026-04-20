from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class OpenRouterConfig:
	api_key: str | None
	default_model: str
	http_referer: str = "https://localhost"
	x_title: str = "multi-agent-research-system"
	timeout_seconds: int = 45


@dataclass
class ChatJSONResult:
	model: str
	prompt: str
	raw_content: str
	parsed_json: dict[str, Any]


class OpenRouterClient:
	def __init__(self, config: OpenRouterConfig) -> None:
		self.config = config

	@property
	def enabled(self) -> bool:
		return bool(self.config.api_key)

	def chat_json(
		self,
		prompt: str,
		model: str | None = None,
		system_prompt: str | None = None,
		temperature: float = 0.2,
	) -> dict[str, Any]:
		result = self.chat_json_with_meta(
			prompt=prompt,
			model=model,
			system_prompt=system_prompt,
			temperature=temperature,
		)
		return result.parsed_json

	def chat_json_with_meta(
		self,
		prompt: str,
		model: str | None = None,
		system_prompt: str | None = None,
		temperature: float = 0.2,
	) -> ChatJSONResult:
		if not self.enabled:
			raise RuntimeError("OpenRouter is not configured")

		model_name = model or self.config.default_model

		messages: list[dict[str, str]] = []
		if system_prompt:
			messages.append({"role": "system", "content": system_prompt})
		messages.append({"role": "user", "content": prompt})

		payload = {
			"model": model_name,
			"messages": messages,
			"temperature": temperature,
			"response_format": {"type": "json_object"},
		}

		body = json.dumps(payload).encode("utf-8")
		headers = {
			"Authorization": f"Bearer {self.config.api_key}",
			"Content-Type": "application/json",
			"HTTP-Referer": self.config.http_referer,
			"X-Title": self.config.x_title,
		}

		request = Request(
			url="https://openrouter.ai/api/v1/chat/completions",
			data=body,
			headers=headers,
			method="POST",
		)

		try:
			with urlopen(request, timeout=self.config.timeout_seconds) as response:
				response_data = json.loads(response.read().decode("utf-8"))
		except HTTPError as exc:
			raise RuntimeError(f"OpenRouter HTTP error: {exc.code}") from exc
		except URLError as exc:
			raise RuntimeError(f"OpenRouter network error: {exc.reason}") from exc

		content = (
			response_data.get("choices", [{}])[0]
			.get("message", {})
			.get("content", "")
		)
		parsed = self._parse_json_content(content)
		return ChatJSONResult(
			model=model_name,
			prompt=prompt,
			raw_content=str(content),
			parsed_json=parsed,
		)

	def _parse_json_content(self, content: str) -> dict[str, Any]:
		text = str(content).strip()
		if not text:
			raise ValueError("LLM returned empty content")

		try:
			data = json.loads(text)
			if isinstance(data, dict):
				return data
		except json.JSONDecodeError:
			pass

		match = re.search(r"\{[\s\S]*\}", text)
		if not match:
			raise ValueError("No JSON object found in LLM response")

		data = json.loads(match.group(0))
		if not isinstance(data, dict):
			raise ValueError("LLM JSON payload must be an object")
		return data
