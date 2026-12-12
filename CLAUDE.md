# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Stack

- Backend in `backend/`: Python `>=3.14`, managed with `uv`. Run commands from `backend/`.
- Commands: `uv sync`, `uv run backend`, `uv run python first_call.py`.

## LLM calls

Calls use the Anthropic SDK but go through the Vercel AI Gateway (`base_url="https://ai-gateway.vercel.sh"`), authenticated with `AI_GATEWAY_API_KEY`. The model is set by the `LLM_MODEL` env var, in the gateway's `provider/model` format (e.g. `google/gemini-2.5-flash`). Never hardcode a model. Both variables are loaded from the untracked `backend/.env`.
