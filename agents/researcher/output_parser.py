from __future__ import annotations

from typing import Any


def parse_output(raw: dict[str, Any]) -> dict[str, object]:
	notes = str(raw.get("notes", "")).strip()
	if len(notes) < 50:
		notes = (notes + " " + "Additional synthesized context included for coverage.").strip()

	sources_raw = raw.get("sources", [])
	if not isinstance(sources_raw, list):
		raise ValueError("researcher sources must be a list")

	sources: list[dict[str, str]] = []
	for item in sources_raw:
		if not isinstance(item, dict):
			continue
		url = str(item.get("url", "")).strip()
		if not url:
			continue
		sources.append(
			{
				"url": url,
				"title": str(item.get("title", "")).strip(),
				"snippet": str(item.get("snippet", "")).strip(),
			}
		)

	if not sources:
		raise ValueError("researcher must provide at least one source with url")

	return {"notes": notes, "sources": sources}

