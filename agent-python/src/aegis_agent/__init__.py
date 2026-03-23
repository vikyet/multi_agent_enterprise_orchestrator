"""Aegis agent-python: LangGraph workflow with Auditor, Research, Supervisor, and human approval."""

from pathlib import Path

from dotenv import load_dotenv

# Load .env from agent-python/ so keys work regardless of cwd
_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(_env_path)
