
"""Client configuration loader for the Food Menu & Feedback Agent."""

from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "client.yaml"

REQUIRED_FIELDS = [
    "client_id",
    "client_name",
    "business_type",
    "city",
    "language",
    "timezone",
    "currency",
    "branding",
    "features",
    "needs_approval",
]

REQUIRED_APPROVAL_ACTIONS = {
    "send_message",
    "submit_feedback",
    "simulate_payment",
    "schedule_event",
}


def load_client_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate a client's YAML configuration."""

    path = Path(config_path) if config_path else DEFAULT_CONFIG

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    if not path.exists():
        raise FileNotFoundError(
            f"Client configuration not found: {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Client configuration must be a YAML mapping.")

    missing = [
        field for field in REQUIRED_FIELDS
        if field not in config
    ]

    if missing:
        raise ValueError(
            f"Missing required client fields: {', '.join(missing)}"
        )

    for field in ("client_id", "client_name", "business_type",
                  "city", "language", "timezone", "currency"):
        if not isinstance(config[field], str) or not config[field].strip():
            raise ValueError(f"Invalid or empty client field: {field}")

    for section in ("branding", "features"):
        if not isinstance(config[section], dict):
            raise ValueError(f"{section} must be a YAML mapping.")

    if not isinstance(config["needs_approval"], list):
        raise ValueError("needs_approval must be a YAML list.")

    configured_approvals = set(config["needs_approval"])

    if not REQUIRED_APPROVAL_ACTIONS.issubset(configured_approvals):
        raise ValueError(
            "Client configuration cannot remove mandatory approval actions."
        )

    if not all(isinstance(item, str) for item in config["needs_approval"]):
        raise ValueError("Every approval action must be a string.")

    if not isinstance(config["features"], dict):
        raise ValueError("features must be a mapping.")

    if not all(isinstance(value, bool) for value in config["features"].values()):
        raise ValueError("Every feature flag must be true or false.")

    if not isinstance(config["branding"].get("assistant_name"), str):
        raise ValueError("branding.assistant_name must be a string.")

    if not isinstance(config["branding"].get("welcome_message"), str):
        raise ValueError("branding.welcome_message must be a string.")

    return config


def get_active_client(config_path: str | Path | None = None) -> dict[str, Any]:
    """Return the currently selected client's configuration."""

    return load_client_config(config_path)
