from __future__ import annotations

from typing import Any, Callable

from agents.critic.agent import CriticAgent
from agents.planner.agent import PlannerAgent
from agents.researcher.agent import ResearcherAgent
from agents.writer.agent import WriterAgent
from config.settings import load_settings
from core.openrouter_client import OpenRouterClient, OpenRouterConfig
from core.validator import validate_state
from observability.tracer import TraceCollector
from prompts.renderer import PromptRenderer
from state.manager import StateManager
from state.schema import WorkflowState


class GraphExecutor:
	def __init__(
		self,
		spec: dict[str, Any],
		event_handler: Callable[[dict[str, Any]], None] | None = None,
		runtime_api_key: str | None = None,
		runtime_model: str | None = None,
	) -> None:
		self.spec = spec
		self.state_manager = StateManager()
		self.trace_collector = TraceCollector()
		self.event_handler = event_handler
		settings = load_settings()
		selected_model = (runtime_model or "").strip() or settings.openrouter_default_model
		selected_api_key = (runtime_api_key or "").strip() or settings.openrouter_api_key
		self.prompt_renderer = PromptRenderer()
		self.llm_client = OpenRouterClient(
			OpenRouterConfig(
				api_key=selected_api_key,
				default_model=selected_model,
				http_referer=settings.openrouter_http_referer,
				x_title=settings.openrouter_x_title,
				timeout_seconds=settings.openrouter_timeout_seconds,
			)
		)

		self.planner = PlannerAgent(
			llm_client=self.llm_client,
			prompt_renderer=self.prompt_renderer,
			model=selected_model,
			trace_callback=self._emit,
		)
		self.researcher = ResearcherAgent(
			llm_client=self.llm_client,
			prompt_renderer=self.prompt_renderer,
			model=selected_model,
			trace_callback=self._emit,
		)
		self.critic = CriticAgent(
			llm_client=self.llm_client,
			prompt_renderer=self.prompt_renderer,
			model=selected_model,
			trace_callback=self._emit,
		)
		self.writer = WriterAgent(
			llm_client=self.llm_client,
			prompt_renderer=self.prompt_renderer,
			model=selected_model,
			trace_callback=self._emit,
		)

	def _emit(self, event: dict[str, Any]) -> None:
		event_type = str(event.get("event_type", "event"))
		agent = str(event.get("agent", "system"))
		model_value = event.get("model")
		model = str(model_value) if model_value is not None else None
		payload = event.get("payload", {})
		payload_dict = payload if isinstance(payload, dict) else {"value": payload}

		self.trace_collector.add(
			event_type=event_type,
			agent=agent,
			model=model,
			payload=payload_dict,
		)

		if self.event_handler:
			self.event_handler(
				{
					"event_type": event_type,
					"agent": agent,
					"model": model,
					"payload": payload_dict,
				}
			)

	def get_trace_events(self) -> list[dict[str, Any]]:
		return self.trace_collector.as_dicts()

	def run(self, query: str) -> WorkflowState:
		if not self.llm_client.enabled:
			raise RuntimeError("OPENROUTER_API_KEY is required. LLM-only mode is enabled.")

		state = self.state_manager.init_state(query)
		self._emit(
			{
				"event_type": "workflow_start",
				"agent": "system",
				"model": None,
				"payload": {"query": query},
			}
		)

		if not self._run_planner(state):
			state.status = "failed"
			self._emit(
				{
					"event_type": "workflow_end",
					"agent": "system",
					"model": None,
					"payload": {"status": state.status},
				}
			)
			return state

		max_critic_loops = 2
		while True:
			self._run_researcher_map(state)
			if not self._run_critic(state):
				break

			score = float(state.critic_feedback.get("score", 0.0))
			needs_retry = bool(state.critic_feedback.get("needs_retry", False))
			critic_loop = int(state.retry_counts.get("critic_loop", 0))

			if score >= 0.3:
				break

			if critic_loop >= max_critic_loops:
				break

			if score < 0.1:
				# Force full re-research on catastrophic score.
				state.critic_feedback["weak_subtopics"] = []

			if not needs_retry:
				break

		self._run_writer(state)
		self._emit(
			{
				"event_type": "workflow_end",
				"agent": "system",
				"model": None,
				"payload": {"status": state.status},
			}
		)
		return state

	def _run_planner(self, state: WorkflowState) -> bool:
		self._emit(
			{
				"event_type": "agent_start",
				"agent": "planner",
				"model": self.planner.model,
				"payload": {"query": state.query},
			}
		)
		try:
			output = self.planner.run(state.query)
			state.subtopics = output["subtopics"]
			state.status = "researching"
			validate_state(state.to_dict(), self.spec)
			self._emit(
				{
					"event_type": "agent_end",
					"agent": "planner",
					"model": self.planner.model,
					"payload": {"subtopics_count": len(state.subtopics)},
				}
			)
			return True
		except Exception as exc:  # pylint: disable=broad-except
			self.state_manager.append_error(state, "planner", str(exc))
			self._emit(
				{
					"event_type": "agent_error",
					"agent": "planner",
					"model": self.planner.model,
					"payload": {"error": str(exc)},
				}
			)
			return False

	def _run_researcher_map(self, state: WorkflowState) -> None:
		weak = state.critic_feedback.get("weak_subtopics") or []
		if isinstance(weak, list) and len(weak) > 0:
			targets = weak
		else:
			targets = state.subtopics

		cycle = int(state.retry_counts.get("critic_loop", 0)) + 1

		for subtopic in targets:
			self._emit(
				{
					"event_type": "agent_start",
					"agent": "researcher",
					"model": self.researcher.model,
					"payload": {"subtopic": subtopic, "cycle": cycle},
				}
			)
			try:
				output = self.researcher.run(subtopic=subtopic, cycle=cycle)
				self.state_manager.upsert_research_data(
					state=state,
					subtopic=subtopic,
					notes=str(output["notes"]),
					sources=list(output["sources"]),
					cycle=cycle,
				)
				self._emit(
					{
						"event_type": "agent_end",
						"agent": "researcher",
						"model": self.researcher.model,
						"payload": {
							"subtopic": subtopic,
							"sources_count": len(output["sources"]),
						},
					}
				)
			except Exception as exc:  # pylint: disable=broad-except
				self.state_manager.append_error(state, "researcher", str(exc), subtopic)
				self._emit(
					{
						"event_type": "agent_error",
						"agent": "researcher",
						"model": self.researcher.model,
						"payload": {"subtopic": subtopic, "error": str(exc)},
					}
				)

	def _run_critic(self, state: WorkflowState) -> bool:
		self._emit(
			{
				"event_type": "agent_start",
				"agent": "critic",
				"model": self.critic.model,
				"payload": {"critic_loop": state.retry_counts.get("critic_loop", 0)},
			}
		)
		try:
			output = self.critic.run(
				research_data=state.research_data,
				previous_feedback=state.critic_feedback,
			)
			state.critic_feedback = {
				"score": output["score"],
				"issues": output["issues"],
				"needs_retry": output["needs_retry"],
				"weak_subtopics": output.get("weak_subtopics", []),
			}
			state.status = "critiquing"
			state.retry_counts["critic_loop"] = int(state.retry_counts.get("critic_loop", 0)) + 1
			validate_state(state.to_dict(), self.spec)
			self._emit(
				{
					"event_type": "agent_end",
					"agent": "critic",
					"model": self.critic.model,
					"payload": {
						"score": output["score"],
						"needs_retry": output["needs_retry"],
					},
				}
			)
			return True
		except Exception as exc:  # pylint: disable=broad-except
			self.state_manager.append_error(state, "critic", str(exc))
			self._emit(
				{
					"event_type": "agent_error",
					"agent": "critic",
					"model": self.critic.model,
					"payload": {"error": str(exc)},
				}
			)
			return False

	def _run_writer(self, state: WorkflowState) -> None:
		self._emit(
			{
				"event_type": "agent_start",
				"agent": "writer",
				"model": self.writer.model,
				"payload": {"research_entries": len(state.research_data)},
			}
		)
		try:
			output = self.writer.run(
				query=state.query,
				research_data=state.research_data,
				critic_feedback=state.critic_feedback,
			)
			state.final_report = output["final_report"]
			state.status = "complete"
			validate_state(state.to_dict(), self.spec)
			self._emit(
				{
					"event_type": "agent_end",
					"agent": "writer",
					"model": self.writer.model,
					"payload": {"report_chars": len(state.final_report or "")},
				}
			)
		except Exception as exc:  # pylint: disable=broad-except
			state.status = "failed"
			self.state_manager.append_error(state, "writer", str(exc))
			self._emit(
				{
					"event_type": "agent_error",
					"agent": "writer",
					"model": self.writer.model,
					"payload": {"error": str(exc)},
				}
			)

