from __future__ import annotations


def build_input(subtopic: str, cycle: int) -> dict[str, object]:
	subtopic_clean = subtopic.strip()
	if not subtopic_clean:
		raise ValueError("researcher subtopic must not be empty")
	if cycle < 1:
		raise ValueError("researcher cycle must be >= 1")
	return {"subtopic": subtopic_clean, "cycle": cycle}

