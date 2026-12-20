"""Public limits use one token allowance, including cached forms and old usage rows."""

from __future__ import annotations

import pytest

from tests.app.conftest import Browser


def _configure(app, user, *, language="en"):
    from bananachat import db
    from bananachat.db import catalog, credits, limits, settings, users
    from tests.app.test_api import roll_out

    roll_out(app)
    with app.app_context():
        policy = limits.get_policy("api")
        policy["window"].update(enabled=True, tokens=1000)
        policy["weekly"].update(enabled=True, tokens=3000)
        limits.set_policy("api", policy, None)
        catalog.update(catalog.get_by_name("qwen3:4b")["id"], is_reasoning=1)
        limits.set_effort_level(user["id"], None, "low")
        prefs = users.get_preferences(user["id"])
        users.save_preferences(user["id"], {**prefs, "interface_language": language})
        credits.charge(user["id"], 50, 50, request_type="api")
        # A row written by a released version remains charged after the lane is retired.
        db.execute("UPDATE credit_ledger SET is_slow=1 WHERE user_id=?", (user["id"],))
    browser = Browser(app)
    browser.login(user["username"])
    return browser


def test_cached_quota_form_cannot_restore_a_retired_allowance(app, make_user):
    from bananachat.db import credits, settings

    user = make_user("oliver")
    browser = _configure(app, user)
    with app.app_context():
        settings.update(quota_auto_approve_enabled=1, quota_auto_approve_max_tokens=2500)
    response = browser.post("/account/quota-request", {
        "tokens": "2k", "slow_tokens": "999999999", "reason": "More room for my project",
    })
    assert response.status_code == 302
    with app.app_context():
        row = credits.user_requests(user["id"])[0]
        assert row["status"] == "approved" and row["new_tokens"] == 2000
        assert not row["new_slow_tokens"]
        assert credits.get_quota(user["id"]) == (2000, 0)
    html = browser.get("/account").get_data(as_text=True)
    assert "2k tokens per 5 hours" in html and "999999999" not in html
