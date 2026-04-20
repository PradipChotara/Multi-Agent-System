from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_spec(spec_path: str | Path) -> dict[str, Any]:
	path = Path(spec_path)
	if not path.exists():
		raise FileNotFoundError(f"Spec file not found: {path}")

	with path.open("r", encoding="utf-8") as f:
		data = yaml.safe_load(f) or {}

	if not isinstance(data, dict):
		raise ValueError("Spec must be a YAML mapping at the root")

	return data

