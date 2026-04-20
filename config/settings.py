from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=_ENV_PATH)


@dataclass
class Settings:
	openrouter_api_key: str | None
	openrouter_default_model: str
	openrouter_planner_model: str
	openrouter_researcher_model: str
	openrouter_critic_model: str
	openrouter_writer_model: str
	openrouter_http_referer: str
	openrouter_x_title: str
	openrouter_timeout_seconds: int


def load_settings() -> Settings:
	default_model = os.getenv(
		"OPENROUTER_DEFAULT_MODEL",
		"",
	)

	return Settings(
		openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
		openrouter_default_model=default_model,
		openrouter_planner_model=os.getenv("OPENROUTER_PLANNER_MODEL", default_model),
		openrouter_researcher_model=os.getenv("OPENROUTER_RESEARCHER_MODEL", default_model),
		openrouter_critic_model=os.getenv("OPENROUTER_CRITIC_MODEL", default_model),
		openrouter_writer_model=os.getenv("OPENROUTER_WRITER_MODEL", default_model),
		openrouter_http_referer=os.getenv("OPENROUTER_HTTP_REFERER", "https://localhost"),
		openrouter_x_title=os.getenv("OPENROUTER_X_TITLE", "multi-agent-research-system"),
		openrouter_timeout_seconds=int(os.getenv("OPENROUTER_TIMEOUT_SECONDS", "45")),
	)

