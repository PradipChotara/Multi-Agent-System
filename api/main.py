from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from core.spec_loader import load_spec
from core.validator import validate_query
from graph.executor import GraphExecutor


st.set_page_config(page_title="Multi-Agent Trace Console", layout="wide")
st.title("Multi-Agent Research System")

st.markdown(
	"""
	<style>
	.badge {
		display: inline-block;
		padding: 0.1rem 0.5rem;
		border-radius: 999px;
		font-size: 0.75rem;
		font-weight: 600;
		margin-left: 0.5rem;
	}
	.badge-high { background: #e6f7ed; color: #137333; }
	.badge-medium { background: #fff8e1; color: #8a6d00; }
	.badge-low { background: #fdecea; color: #b3261e; }
	.badge-unknown { background: #eceff1; color: #37474f; }
	.agent-header {
		background: #ffffff;
		border-radius: 8px;
		padding: 10px 12px;
		margin-top: 8px;
		margin-bottom: 4px;
		font-weight: 700;
		border: 1px solid #e5e7eb;
	}
	.agent-header-latest {
		border-color: #2563eb;
		box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
	}
	</style>
	""",
	unsafe_allow_html=True,
)


def _normalize_trace_event(raw_event: Any) -> dict[str, Any]:
	if isinstance(raw_event, str):
		parts = [p.strip() for p in raw_event.split("|")]
		event_type = parts[0] if parts else "event"
		metadata: dict[str, Any] = {}
		for part in parts[1:]:
			if "=" not in part:
				continue
			key, value = part.split("=", 1)
			metadata[key.strip()] = value.strip()
		agent = str(metadata.get("agent", "system"))
		model = metadata.get("model")
		timestamp = str(metadata.get("timestamp", ""))
		return {
			"event_type": event_type,
			"agent": agent,
			"model": model,
			"timestamp": timestamp,
			"metadata": metadata,
		}

	if isinstance(raw_event, dict):
		event_type = str(raw_event.get("event_type", "event"))
		agent_value = raw_event.get("agent", "system")
		agent = str(agent_value) if agent_value is not None else "system"
		model = raw_event.get("model")
		timestamp = str(raw_event.get("timestamp", ""))
		metadata = raw_event.get("metadata")
		if not isinstance(metadata, dict):
			payload = raw_event.get("payload", {})
			metadata = payload if isinstance(payload, dict) else {"value": payload}

		# Support strings where agent/model are embedded in metadata-style text.
		meta_text = str(raw_event.get("trace", ""))
		if meta_text:
			agent_match = re.search(r"agent\s*=\s*([a-zA-Z_\-]+)", meta_text)
			model_match = re.search(r"model\s*=\s*([^|]+)", meta_text)
			if agent_match:
				agent = agent_match.group(1).strip()
			if model_match and not model:
				model = model_match.group(1).strip()

		return {
			"event_type": event_type,
			"agent": agent,
			"model": model,
			"timestamp": timestamp,
			"metadata": metadata,
		}

	return {
		"event_type": "event",
		"agent": "system",
		"model": None,
		"timestamp": "",
		"metadata": {"value": str(raw_event)},
	}


def _agent_status(agent_events: list[dict[str, Any]], errors: list[dict[str, Any]], agent: str) -> str:
	if any(str(e.get("agent", "")).lower() == agent for e in errors):
		return "failed"
	if any(str(e.get("event_type", "")) == "agent_error" for e in agent_events):
		return "failed"
	if any(str(e.get("event_type", "")) == "agent_end" for e in agent_events):
		return "success"
	if any(str(e.get("event_type", "")) == "agent_start" for e in agent_events):
		return "running"
	return "pending"


def _status_color(status: str) -> str:
	return {
		"success": "#2e7d32",
		"failed": "#c62828",
		"running": "#ed6c02",
		"pending": "#9e9e9e",
	}.get(status, "#9e9e9e")


def _confidence_badge(confidence: str | None) -> str:
	value = (confidence or "unknown").strip().lower()
	css = f"badge-{value}" if value in {"high", "medium", "low"} else "badge-unknown"
	label = value.upper() if value in {"high", "medium", "low"} else "UNKNOWN"
	return f"<span class='badge {css}'>{label}</span>"


def _group_trace_events(trace_events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
	agent_order = ["planner", "researcher", "critic", "writer"]
	agent_groups: dict[str, list[dict[str, Any]]] = {k: [] for k in agent_order}
	system_events: list[dict[str, Any]] = []

	for event in trace_events:
		agent = str(event.get("agent", "system")).lower()
		if agent in agent_groups:
			agent_groups[agent].append(event)
		else:
			system_events.append(event)

	return system_events, agent_groups


def _render_trace_sections(
	container: Any,
	trace_events: list[dict[str, Any]],
	errors: list[dict[str, Any]],
	prefix: str,
) -> None:
	container.empty()
	_, agent_groups = _group_trace_events(trace_events)
	agent_order = ["planner", "researcher", "critic", "writer"]
	active_agents = [agent for agent in agent_order if agent_groups.get(agent)]

	latest_agent = None
	latest_timestamp = ""
	for agent in active_agents:
		for ev in agent_groups.get(agent, []):
			ts = str(ev.get("timestamp", ""))
			if ts and ts > latest_timestamp:
				latest_timestamp = ts
				latest_agent = agent

	with container.container():
		with st.container(border=True):
			st.subheader("Agent Trace")
			if not active_agents:
				st.caption("No agent trace yet. Run a query to see live prompt/response activity.")

			for agent in active_agents:
				events = agent_groups.get(agent, [])
				status = _agent_status(events, errors, agent)
				color = _status_color(status)
				title = agent.upper()
				prompt_events = [
					ev for ev in events if str(ev.get("event_type", "")) in {"prompt_sent", "prompt_received"}
				]
				model = None
				for ev in reversed(prompt_events or events):
					model_value = ev.get("model")
					if model_value:
						model = str(model_value)
						break
				model_label = model or "Unknown"
				header_css = "agent-header agent-header-latest" if agent == latest_agent else "agent-header"
				st.markdown(
					(
						f"<div class='{header_css}' style='border-left: 6px solid {color};'>"
						f"{title} <span class='badge badge-unknown'>{status.upper()}</span>"
						f" <span class='badge badge-unknown'>MODEL: {model_label}</span>"
						"</div>"
					),
					unsafe_allow_html=True,
				)
				with st.expander(f"{prefix} Open {title} Events", expanded=(agent == latest_agent)):
					if not prompt_events:
						st.caption("No LLM prompt/response events yet.")
					for ev in prompt_events:
						event_type = str(ev.get("event_type", ""))
						timestamp = str(ev.get("timestamp", ""))
						metadata = ev.get("metadata", {})
						if event_type == "prompt_sent":
							prompt_text = None
							if isinstance(metadata, dict):
								prompt_text = metadata.get("prompt") if isinstance(metadata.get("prompt"), str) else None
							st.text(f"Prompt sent | {timestamp}")
							if prompt_text:
								st.code(prompt_text, language="text")
							else:
								st.caption("No prompt content available.")
							continue
						if event_type == "prompt_received":
							raw_response = None
							parsed_json = None
							if isinstance(metadata, dict):
								raw_response = metadata.get("raw_response") if isinstance(metadata.get("raw_response"), str) else None
								parsed_json = metadata.get("parsed_json")
							st.text(f"Response received | {timestamp}")
							if raw_response:
								st.code(raw_response, language="text")
							if parsed_json:
								st.json(parsed_json)

if "query_input" not in st.session_state:
	st.session_state.query_input = "impacts of monitors in competitive gaming"

if "trace_events" not in st.session_state:
	st.session_state.trace_events = []
if "trace_errors" not in st.session_state:
	st.session_state.trace_errors = []

ui_col1, ui_col2 = st.columns(2)
with ui_col1:
	ui_api_key = st.text_input("OpenRouter API Key", type="password")
with ui_col2:
	ui_model_name = st.text_input("OpenRouter Model Name")

query = st.text_area(
	"Query",
	value=st.session_state.query_input,
	height=120,
	key="query_input",
)

run_workflow = st.button("Run Workflow", type="primary")
trace_placeholder = st.empty()

if run_workflow:
	try:
		if not ui_api_key.strip():
			st.error("Please enter OpenRouter API Key.")
			st.stop()
		if not ui_model_name.strip():
			st.error("Please enter OpenRouter Model Name.")
			st.stop()

		st.markdown(f"**Running query:** {query}")
		spec = load_spec(Path("spec") / "spec.yaml")
		validate_query(query, spec)
		print(f"[UI] Selected model: {ui_model_name.strip()}", flush=True)
		st.session_state.trace_events = []
		st.session_state.trace_errors = []
		live_trace_events: list[dict[str, Any]] = st.session_state.trace_events

		def _collector(event: dict[str, Any]) -> None:
			normalized = _normalize_trace_event(event)
			live_trace_events.append(normalized)

			# Print agent → model call to terminal when an agent starts.
			event_type = normalized.get("event_type", "")
			agent = normalized.get("agent", "system")
			model = normalized.get("model") or ui_model_name.strip()
			if event_type == "agent_start":
				print(f"[AGENT CALL] {agent.upper()} → {model}", flush=True)

			# Render live grouped trace updates as events arrive.
			_render_trace_sections(
				container=trace_placeholder,
				trace_events=live_trace_events,
				errors=[],
				prefix="live",
			)

		executor = GraphExecutor(
			spec,
			event_handler=_collector,
			runtime_api_key=ui_api_key.strip(),
			runtime_model=ui_model_name.strip(),
		)
		state = executor.run(query)
		trace_events = live_trace_events or [_normalize_trace_event(ev) for ev in executor.get_trace_events()]

		st.subheader("Run Summary")
		col1, col2, col3, col4 = st.columns(4)
		col1.metric("Status", str(state.status))

		with col2:
			with st.expander(f"Subtopics: {len(state.subtopics)}", expanded=False):
				for topic in state.subtopics:
					st.markdown(f"- {topic}")

		with col3:
			with st.expander(f"Research Entries: {len(state.research_data)}", expanded=False):
				for subtopic in state.research_data.keys():
					entry = state.research_data.get(subtopic, {})
					confidence = entry.get("confidence") if isinstance(entry, dict) else None
					cycle = entry.get("cycle", "-") if isinstance(entry, dict) else "-"
					st.markdown(
						f"- **{subtopic}** {_confidence_badge(str(confidence) if confidence else None)} | cycle: {cycle}",
						unsafe_allow_html=True,
					)

		col4.metric("Critic Score", float(state.critic_feedback.get("score", 0.0)))

		st.session_state.trace_errors = state.errors

		# Final render pass with real error statuses after workflow completes.
		_render_trace_sections(
			container=trace_placeholder,
			trace_events=trace_events,
			errors=state.errors,
			prefix="final",
		)

		st.subheader("Final Report")
		st.markdown(state.final_report or "")

		if state.errors:
			st.subheader("Errors")
			st.json(state.errors)

	except Exception as exc:  # pylint: disable=broad-except
		st.error(str(exc))

_render_trace_sections(
	container=trace_placeholder,
	trace_events=st.session_state.trace_events,
	errors=st.session_state.trace_errors,
	prefix="latest",
)

