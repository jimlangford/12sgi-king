"""The connector service reports the host computer's sign-ins instead of "needs_auth" for all of them."""
import json
import time

import pytest

from services.connectors import token_store


@pytest.fixture
def host(tmp_path, monkeypatch):
    database = tmp_path / "tokens.db"
    token_store._init_db(database)
    report = tmp_path / "host_connections.json"
    monkeypatch.setattr(token_store, "_HOST_STATUS", report)

    def write(channels, age=0):
        report.write_text(json.dumps({"checked_at": int(time.time()) - age,
                                      "channels": {k: {"state": v} for k, v in channels.items()}}))

    return database, write


def card(host, platform):
    return token_store.status_card(platform, db_path=host[0])


def test_a_host_sign_in_counts(host):
    host[1]({"linkedin": "ready", "youtube": "app_secret_rejected"})
    assert card(host, "linkedin")["status"] == "valid" and card(host, "linkedin")["source"] == "host"
    assert card(host, "youtube")["status"] == "needs_auth" and card(host, "youtube")["host_state"] == "app_secret_rejected"


@pytest.mark.parametrize("channels,age", [({}, 0), ({"linkedin": "ready"}, 4 * 3600), ({"linkedin": "unknown"}, 0)])
def test_without_a_recent_answer_it_still_asks_for_sign_in(host, channels, age):
    host[1](channels, age)
    found = card(host, "linkedin")
    assert found["status"] == "needs_auth" and "source" not in found


def test_a_token_stored_in_the_service_wins(host):
    host[1]({"linkedin": "signed_out"})
    token_store.upsert_token("linkedin", access_token="t", db_path=host[0])
    assert card(host, "linkedin")["status"] == "valid" and "source" not in card(host, "linkedin")
