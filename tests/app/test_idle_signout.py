"""Signing out after inactivity: a session without "Keep me signed in" (a shared or public computer) ends after
BC_IDLE_MINUTES nobody used it; one kept signed in does not. Requests that pages make by themselves do not
count as use."""

from __future__ import annotations

import json
import re

import pytest

from .test_hosting_signin import _make_user, _user, _whoami
from .test_suite_signout import _password_sign_in

NAVIGATION = {"Sec-Fetch-Mode": "navigate", "Sec-Fetch-User": "?1", "Sec-Fetch-Dest": "document"}
BACKGROUND = {"Sec-Fetch-Mode": "cors", "Sec-Fetch-Site": "same-origin", "Sec-Fetch-Dest": "empty"}


def _signed_in(app, *, keep=False, username="walker"):
    _make_user(app, username)
    browser = app.test_client()
    assert _password_sign_in(app, browser, username, keep=keep).status_code == 302
    return browser


def _age(app, username, minutes):
    """Pretend the session's last recorded activity was *minutes* ago."""
    from bananachat import db

    with app.app_context():
        db.execute("UPDATE auth_sessions SET last_seen_at=? WHERE user_id=?",
                   (db.now(-_minutes(minutes)), _user(app, username)["id"]))


def _minutes(minutes):
    from datetime import timedelta

    return timedelta(minutes=minutes)


def _last_seen(app, username):
    from bananachat import db

    with app.app_context():
        return db.scalar("SELECT last_seen_at FROM auth_sessions WHERE user_id=?", (_user(app, username)["id"],))


def _csrf(browser):
    page = browser.get("/account").get_data(as_text=True)
    return json.loads(re.search(r'id="bc-boot">(.*?)</script>', page, re.S).group(1))


def test_a_session_not_kept_ends_after_ten_minutes_without_activity(make_app):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app)
    _age(app, "walker", 9)
    assert _whoami(browser) == "walker"
    _age(app, "walker", 11)
    response = browser.get("/account", headers=NAVIGATION)
    assert response.status_code == 302 and "/login" in response.headers["Location"]
    page = browser.get(response.headers["Location"]).get_data(as_text=True)
    assert "You were signed out after 10 minutes without activity." in page
    assert _last_seen(app, "walker") is None, "the session is gone, not only refused"


def test_a_session_kept_signed_in_is_not_affected(make_app):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app, keep=True)
    _age(app, "walker", 600)
    assert _whoami(browser) == "walker"
    assert _csrf(browser)["idle"] is None


def test_zero_minutes_switches_it_off(make_app):
    app = make_app(BC_IDLE_MINUTES=0, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app)
    _age(app, "walker", 600)
    assert _whoami(browser) == "walker"
    assert _csrf(browser)["idle"] is None


def test_requests_a_page_makes_by_itself_do_not_count_as_activity(make_app):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app)
    _age(app, "walker", 8)
    before = _last_seen(app, "walker")
    assert browser.get("/status", headers=BACKGROUND).status_code == 200
    # A reload or a redirect the page started itself is a navigation, but not one the person made.
    browser.get("/account", headers={**NAVIGATION, "Sec-Fetch-User": ""})
    assert _last_seen(app, "walker") == before
    browser.get("/account", headers=NAVIGATION)
    assert _last_seen(app, "walker") != before


def test_typing_or_scrolling_reported_by_the_page_counts(make_app):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app)
    boot = _csrf(browser)
    assert boot["idle"] == {"seconds": 600, "activity": "/session/activity", "url": "/session/idle"}
    _age(app, "walker", 8)
    before = _last_seen(app, "walker")
    response = browser.post("/session/activity", headers={**BACKGROUND, "X-CSRF-Token": boot["csrf"],
                                                          "Accept": "application/json"})
    assert response.status_code == 204
    assert _last_seen(app, "walker") != before
    _age(app, "walker", 9)
    assert _whoami(browser) == "walker"


def test_the_report_needs_the_csrf_token_and_a_session(make_app):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app)
    assert browser.post("/session/activity", headers=BACKGROUND).status_code == 400
    assert app.test_client().post("/session/activity", headers={"Accept": "application/json"}).status_code in (400, 401)


@pytest.mark.parametrize(("idle", "ends"), [(9, True), (3, False)])
def test_the_page_that_saw_nobody_signs_out_unless_another_tab_kept_it(make_app, idle, ends):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app)
    _age(app, "walker", idle)
    response = browser.get("/session/idle?next=/account")
    if ends:
        assert response.headers["Location"].startswith("/login")
        assert "next=/account" in response.headers["Location"]
        assert "idle=1" in response.headers["Location"]
        page = browser.get(response.headers["Location"]).get_data(as_text=True)
        assert page.count("signed out after 10 minutes") == 1 and "Sign in to continue." not in page
        assert _whoami(browser) is None
    else:
        assert response.headers["Location"] == "/account"
        assert _whoami(browser) == "walker"


def test_the_idle_page_never_ends_a_session_kept_signed_in(make_app):
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    browser = _signed_in(app, keep=True)
    _age(app, "walker", 60)
    assert browser.get("/session/idle?next=/account").headers["Location"] == "/account"
    assert _whoami(browser) == "walker"


def test_the_sign_in_page_says_what_leaving_the_box_unticked_means(make_app):
    page = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en").test_client().get("/login").get_data(as_text=True)
    assert "Leave this unticked on a shared or public computer." in page
    page = make_app(BC_IDLE_MINUTES=0, BC_DEFAULT_LANGUAGE="en").test_client().get("/login").get_data(as_text=True)
    assert 'id="keep-hint"' not in page


# In a browser: the open page gives way to the sign-in page once nobody used it, and use keeps it.


@pytest.fixture(scope="module")
def chromium():
    sync_api = pytest.importorskip("playwright.sync_api")
    from tests.app.browser_helpers import chromium_executable

    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(executable_path=chromium_executable())
        except Exception as error:  # noqa: BLE001 - optional browser dependency
            pytest.skip(f"Chromium is not available: {error}")
        yield browser
        browser.close()


@pytest.fixture
def idle_page(make_app, chromium):
    import threading

    from werkzeug.serving import make_server

    from tests.app.fixtures import Browser

    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    _make_user(app, "walker")
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    signed_in = Browser(app)
    signed_in.login("walker")
    cookie = signed_in.client.get_cookie(app.config.get("SESSION_COOKIE_NAME", "session"))
    context = chromium.new_context(viewport={"width": 1000, "height": 700})
    context.add_cookies([{"name": cookie.key, "value": cookie.value, "url": base}])
    page = context.new_page()
    page.clock.install()
    page.goto(base + "/account")
    yield app, page
    context.close()
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_the_open_page_shows_the_sign_in_page_once_nobody_used_it(idle_page):
    app, page = idle_page
    page.clock.run_for(9 * 60 * 1000)
    assert page.url.endswith("/account")
    _age(app, "walker", 11)  # the server's clock does not move with the page's
    page.clock.run_for(2 * 60 * 1000)
    page.wait_for_url("**/login?next=/account&idle=1")
    assert "You were signed out after 10 minutes without activity." in page.content()
    assert "walker" not in page.content()


def test_typing_keeps_the_page(idle_page):
    _app, page = idle_page
    for _ in range(4):
        page.clock.run_for(4 * 60 * 1000)
        page.keyboard.press("Shift")
    assert page.url.endswith("/account")



def test_the_sign_in_page_shows_one_message_at_a_time(make_app):
    """Why the page asks ("Sign in to continue") shows only while nothing just happened."""
    app = make_app(BC_IDLE_MINUTES=10, BC_DEFAULT_LANGUAGE="en")
    page = app.test_client().get("/login?next=/account").get_data(as_text=True)
    assert page.count('<div class="alert ') == 1 and "Sign in to continue." in page
    browser = _signed_in(app)
    _age(app, "walker", 11)
    page = browser.get(browser.get("/account", headers=NAVIGATION).headers["Location"]).get_data(as_text=True)
    assert page.count('<div class="alert ') == 1 and "signed out after 10 minutes" in page
