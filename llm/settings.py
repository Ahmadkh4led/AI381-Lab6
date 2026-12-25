"""Shared LLM settings for the Lab 6 vLLM CPU deployment.

Environment variables override these defaults. The default is the model
required by the current Lab 6 brief, not the legacy Ollama starter model.
"""

import os

DEFAULT_MODEL = "Qwen/Qwen3-0.6B"
NO_THINKING = {"chat_template_kwargs": {"enable_thinking": False}}


def model() -> str:
    return os.getenv("LLM_MODEL", DEFAULT_MODEL)
