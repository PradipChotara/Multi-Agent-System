from __future__ import annotations

import argparse
import json
from pathlib import Path

from core.spec_loader import load_spec
from core.validator import validate_query
from graph.executor import GraphExecutor


def _print_event(event: dict[str, object]) -> None:
	event_type = str(event.get("event_type", "event"))
	agent = str(event.get("agent", "system"))
	model = event.get("model")
	payload = event.get("payload", {})
	if not isinstance(payload, dict):
		payload = {"value": payload}

	print(f"\n[progress] {event_type} | agent={agent} | model={model}")

	if event_type == "prompt_sent":
		prompt = str(payload.get("prompt", ""))
		print("[prompt sent]")
		print(prompt)
	elif event_type == "prompt_received":
		raw_response = str(payload.get("raw_response", ""))
		parsed_json = payload.get("parsed_json", {})
		print("[prompt receiver/raw response]")
		print(raw_response)
		print("[parsed response json]")
		print(json.dumps(parsed_json, indent=2, ensure_ascii=True))
	else:
		if payload:
			print(json.dumps(payload, indent=2, ensure_ascii=True))


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="Run the multi-agent research workflow")
	parser.add_argument("query", type=str, help="Research query")
	parser.add_argument(
		"--spec",
		type=str,
		default=str(Path("spec") / "spec.yaml"),
		help="Path to YAML spec",
	)
	return parser.parse_args()


def main() -> int:
	args = parse_args()
	spec = load_spec(args.spec)
	validate_query(args.query, spec)

	executor = GraphExecutor(spec, event_handler=_print_event)
	state = executor.run(args.query)

	print(f"status: {state.status}")
	print(f"subtopics: {len(state.subtopics)}")
	print(f"research_entries: {len(state.research_data)}")
	print(f"critic_score: {state.critic_feedback.get('score', 0)}")
	print("--- final_report ---")
	print(state.final_report[:1200])
	if state.errors:
		print("--- errors ---")
		for err in state.errors:
			print(err)

	return 0 if state.status == "complete" else 1


if __name__ == "__main__":
	raise SystemExit(main())

