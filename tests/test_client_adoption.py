
"""Day 17 tests for multi-client configuration adoption."""

import pytest

from app.client_config import (
    get_active_client,
    load_client_config,
    REQUIRED_APPROVAL_ACTIONS,
)


CLIENT_A = "config/client.yaml"
CLIENT_B = "config/client_b.yaml"


def test_client_a_configuration_loads():
    client = load_client_config(CLIENT_A)

    assert client["client_id"] == "demo_pg"
    assert client["client_name"] == "Demo PG"
    assert client["city"] == "Hyderabad"


def test_client_b_configuration_loads():
    client = load_client_config(CLIENT_B)

    assert client["client_id"] == "sunrise_hostel"
    assert client["client_name"] == "Sunrise Student Hostel"
    assert client["city"] == "Bengaluru"


def test_client_swap_changes_configuration_only():
    client_a = get_active_client(CLIENT_A)
    client_b = get_active_client(CLIENT_B)

    assert client_a["client_id"] != client_b["client_id"]
    assert client_a["client_name"] != client_b["client_name"]
    assert client_a["city"] != client_b["city"]

    assert client_a["timezone"] == client_b["timezone"]
    assert client_a["currency"] == client_b["currency"]


def test_client_branding_is_independent():
    client_a = load_client_config(CLIENT_A)
    client_b = load_client_config(CLIENT_B)

    assert (
        client_a["branding"]["assistant_name"]
        != client_b["branding"]["assistant_name"]
    )

    assert (
        client_a["branding"]["welcome_message"]
        != client_b["branding"]["welcome_message"]
    )


def test_client_features_are_independent():
    client_a = load_client_config(CLIENT_A)
    client_b = load_client_config(CLIENT_B)

    assert client_a["features"]["weekly_reports"] is True
    assert client_b["features"]["weekly_reports"] is False


def test_both_clients_preserve_mandatory_approvals():
    for path in (CLIENT_A, CLIENT_B):
        client = load_client_config(path)

        assert REQUIRED_APPROVAL_ACTIONS.issubset(
            set(client["needs_approval"])
        )


def test_missing_configuration_fails():
    with pytest.raises(FileNotFoundError):
        load_client_config("config/nonexistent_client.yaml")


def test_missing_required_approval_is_rejected(tmp_path):
    config_file = tmp_path / "unsafe_client.yaml"

    config_file.write_text(
        """
client_id: unsafe
client_name: Unsafe Client
business_type: hostel
city: Hyderabad
language: en
timezone: Asia/Kolkata
currency: INR
branding:
  assistant_name: Unsafe Assistant
  welcome_message: Welcome
features:
  menu_lookup: true
needs_approval:
  - send_message
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="mandatory approval"):
        load_client_config(config_file)
