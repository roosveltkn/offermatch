# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## State of the project

OfferMatch is at a very early stage. The root README is just a title. `frontend/` contains only a `.gitignore` (no framework chosen yet). `backend/` is a `uv`-managed Python package with a placeholder `main()` in [backend/src/backend/__init__.py](backend/src/backend/__init__.py) and a smoke-test script, [backend/first_call.py](backend/first_call.py). Update this file as real structure emerges.

## Backend (`backend/`)

- Python `>=3.14`, managed with `uv` (`uv.lock`, `.venv/` inside `backend/`, build backend `uv_build`). Run commands from `backend/`.
- Install/sync: `uv sync`
- Run the console script: `uv run backend`
- Run the LLM smoke test: `uv run python first_call.py`
- No test runner, linter, or formatter is configured yet.

### LLM access

The Anthropic SDK is not called against Anthropic directly. It goes through the **Vercel AI Gateway** (`base_url="https://ai-gateway.vercel.sh"`), authenticated with `AI_GATEWAY_API_KEY`. The model comes from the `LLM_MODEL` env var, so the model ID must be in the gateway's format. Both variables are loaded from `backend/.env` via `python-dotenv`. That file holds a secret and must stay untracked.
