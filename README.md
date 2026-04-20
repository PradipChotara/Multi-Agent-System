# Multi-Agent Research System

Spec-driven baseline implementation for a planner -> researcher_map -> critic -> writer workflow.

## Quick start

1. Create and activate a Python environment.
2. Install dependencies:

	pip install -r requirements.txt

3. Create/update `.env` in project root and set your OpenRouter values.

Example variables are already provided in `.env`.

4. Set OpenRouter API key in `.env`:

	OPENROUTER_API_KEY=your_key_here

5. Optional: choose free models in `.env` (defaults are free models):

	$env:OPENROUTER_DEFAULT_MODEL="meta-llama/llama-3.1-8b-instruct:free"
	$env:OPENROUTER_PLANNER_MODEL="meta-llama/llama-3.1-8b-instruct:free"
	$env:OPENROUTER_RESEARCHER_MODEL="meta-llama/llama-3.1-8b-instruct:free"
	$env:OPENROUTER_CRITIC_MODEL="meta-llama/llama-3.1-8b-instruct:free"
	$env:OPENROUTER_WRITER_MODEL="meta-llama/llama-3.1-8b-instruct:free"

6. Run:

	python main.py "Your research query here"

6. Run Streamlit trace UI:

	streamlit run api/main.py

## What is implemented

- Spec loading from `spec/spec.yaml`
- Query and state validation against spec constraints
- Planner, researcher, critic, writer agents with structured outputs
- Retry loop controlled by critic score and weak subtopics
- Final report generation and error tracking
- Prompt templates loaded from `prompts/templates/*.j2`
- OpenRouter integration across planner/researcher/critic/writer agents
- LLM-only execution for planner/researcher/critic/writer (no rule-based fallback)
- Live terminal progress logs with agent/model/prompt sent/prompt receiver response
- Streamlit app for trace inspection at `api/main.py`

## Notes

- `tools/web_search.py` uses DuckDuckGo (`duckduckgo-search`) via a provider interface.
- If provider calls fail (for example network/rate-limit), it falls back to deterministic references so the workflow can continue.
- API keys are read from environment variables and not stored in source files.
- In LLM-only mode, workflow run will fail if OpenRouter key is missing.

