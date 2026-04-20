from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined


class PromptRenderer:
	def __init__(self, templates_dir: str | Path | None = None) -> None:
		base = Path(templates_dir) if templates_dir else Path("prompts") / "templates"
		env = Environment(
			loader=FileSystemLoader(str(base)),
			autoescape=False,
			trim_blocks=True,
			lstrip_blocks=True,
			undefined=StrictUndefined,
		)
		self._env = env

	def render(self, template_name: str, **kwargs: Any) -> str:
		template = self._env.get_template(template_name)
		return template.render(**kwargs)

