"""Secrets for workflow steps: {{secrets.NAME}} is filled from the env variable FLOWPILOT_SECRET_NAME.

The real value is used only while a step runs. Anything saved (step input, output, errors)
goes through redact() first, so a secret never reaches the database or the public demo.
"""

import os
from typing import Any

PREFIX = "FLOWPILOT_SECRET_"


def load_secrets() -> dict[str, str]:
    """Only variables with the prefix count, so a workflow can't read LLM_API_KEY or API_KEY."""
    return {name[len(PREFIX) :]: value for name, value in os.environ.items() if name.startswith(PREFIX) and value}


def redact(value: Any, secrets: dict[str, str]) -> Any:
    """Replace every secret value with *** inside strings, dicts and lists."""
    if isinstance(value, str):
        for secret in secrets.values():
            value = value.replace(secret, "***")
        return value
    if isinstance(value, dict):
        return {key: redact(item, secrets) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item, secrets) for item in value]
    return value
