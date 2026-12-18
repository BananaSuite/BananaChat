"""One sign-in and one sign-out for the suite: "Keep me signed in" here and on BananaWiki Hosting, signing out
of BananaChat signs the portal account out everywhere, and the portal's sign-outs end the sessions here."""

from __future__ import annotations

import base64
import re
import time
from urllib.parse import parse_qs

import pytest

import bananachat.services.hosting_signin as hosting_signin

from .test_hosting_signin import CLIENT_ID, CLIENT_SECRET, _hosting_sign_in, _link, _make_user, _user, _whoami
from .test_hosting_signin import happ, portal  # noqa: F401 - fixtures


def _session_cookie(response, app):
    name = app.config["SESSION_COOKIE_NAME"]
    return next(header for header in response.headers.getlist("Set-Cookie") if name + "=" in header.split(";")[0])


def _sessions(app, username):
    from bananachat import db

    with app.app_context():
        return [dict(row) for row in db.query("SELECT keep_signed_in, created_at, expires_at FROM auth_sessions "
                                              "WHERE user_id=?", (_user(app, username)["id"],))]


def _password_sign_in(app, browser, username, *, keep):
    page = browser.get("/login").get_data(as_text=True)
    form = dict(re.findall(r'name="(csrf_token|_ts|form_started)" value="([^"]*)"', page))
    data = {"username": username, "password": f"{username}-password", **form}
    if keep:
        data["keep_signed_in"] = "1"
    time.sleep(0.6)
    return browser.post("/login", data=data)


@pytest.mark.parametrize("keep", [True, False])
def test_keep_me_signed_in_decides_the_cookie_and_the_session(make_app, keep):
    app = make_app(BC_REMEMBER_DAYS=30, BC_SESSION_DAYS=7)
    _make_user(app, "keeper")
    browser = app.test_client()
    response = _password_sign_in(app, browser, "keeper", keep=keep)
    assert response.status_code == 302, response.get_data(as_text=True)[:400]
    assert ("Expires=" in _session_cookie(response, app)) is keep
    (row,) = _sessions(app, "keeper")
    assert row["keep_signed_in"] == int(keep)


def test_the_sign_in_page_offers_the_choice(make_app):
    page = make_app().test_client().get("/login").get_data(as_text=True)
    assert 'name="keep_signed_in"' in page and "Stay signed in for 7 days" not in page


@pytest.mark.parametrize("keep", [True, False])
def test_a_hosting_sign_in_follows_the_portals_choice(happ, portal, keep):  # noqa: F811
    _make_user(happ, "linked")
    _link(happ, "linked", "acct-1")
    original = portal.request

    def with_claim(method, path, **kwargs):
        status, body = original(method, path, **kwargs)
        if path == "/oauth/userinfo" and status == 200:
            body = {**body, "keep_signed_in": keep}
        return status, body

    hosting_signin._request = with_claim  # restored by the portal fixture
    browser = happ.test_client()
    response = _hosting_sign_in(browser, portal, "acct-1", "linked")
    assert response.status_code == 302
    assert _whoami(browser) == "linked"
    (row,) = _sessions(happ, "linked")
    assert row["keep_signed_in"] == int(keep)


def test_signing_out_asks_the_portal_to_sign_the_account_out_everywhere(happ, portal):  # noqa: F811
    _make_user(happ, "leaver")
    _link(happ, "leaver", "acct-9")
    sent = []
    original = portal.request

    def recording(method, path, *, headers, body=None, **kwargs):
        if path == "/oauth/signout":
            sent.append((headers.get("Authorization"), parse_qs(body.decode())))
            return 200, {"ok": True}
        return original(method, path, headers=headers, body=body, **kwargs)

    hosting_signin._request = recording
    browser = happ.test_client()
    _hosting_sign_in(browser, portal, "acct-9", "leaver")
    page = browser.get("/logout").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    assert browser.post("/logout", data={"csrf_token": token}).status_code == 302
    expected = "Basic " + base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    assert sent == [(expected, {"account_id": ["acct-9"]})]
    assert _whoami(browser) is None


def test_the_portals_sign_outs_end_the_sessions_here(happ, portal):  # noqa: F811
    from bananachat import db

    _make_user(happ, "elsewhere")
    _link(happ, "elsewhere", "acct-5")
    browser = happ.test_client()
    _hosting_sign_in(browser, portal, "acct-5", "elsewhere")
    assert _whoami(browser) == "elsewhere"
    events = {"events": [{"id": 7, "account_id": "acct-5", "wiki_user_id": "", "reason": "signed_out",
                          "at": db.now()}], "latest": 7, "more": False}

    def signouts(method, path, *, headers, body=None, **kwargs):
        assert path.startswith("/oauth/signouts?") and headers["Authorization"].startswith("Basic ")
        return 200, events if "after=0" in path else {"events": [], "latest": 7, "more": False}

    hosting_signin._request = signouts
    with happ.app_context():
        assert hosting_signin.apply_signouts() == 1
        assert hosting_signin.apply_signouts() == 0, "the cursor moved on"
        assert db.scalar("SELECT cursor FROM hosting_signout_state WHERE id=1") == 7
    assert _whoami(browser) is None


def test_the_portals_sign_outs_leave_password_sessions_alone(happ, portal):  # noqa: F811
    from bananachat import db

    _make_user(happ, "both")
    _link(happ, "both", "acct-8")
    browser = happ.test_client()
    assert _password_sign_in(happ, browser, "both", keep=False).status_code == 302
    hosting_signin._request = lambda method, path, **kwargs: (200, {
        "events": [{"id": 1, "account_id": "acct-8", "at": db.now()}], "latest": 1, "more": False})
    with happ.app_context():
        assert hosting_signin.apply_signouts() == 0
    assert _whoami(browser) == "both"


def test_a_bad_event_is_refused_and_nothing_ends(happ, portal):  # noqa: F811
    _make_user(happ, "stays")
    _link(happ, "stays", "acct-6")
    browser = happ.test_client()
    _hosting_sign_in(browser, portal, "acct-6", "stays")
    hosting_signin._request = lambda method, path, **kwargs: (200, {"events": [{"id": "x"}], "latest": 1})
    with happ.app_context():
        assert hosting_signin.apply_signouts() == 0
    assert _whoami(browser) == "stays"


# ----- a deleted portal account -----------------------------------------------------

def _deliver(happ, *events):
    """Hand the portal's *events* (``(account id, reason)``) to :func:`hosting_signin.apply_signouts`."""
    from bananachat import db

    with happ.app_context():
        moment = db.now()
    page = {"events": [{"id": number, "account_id": account_id, "wiki_user_id": "", "reason": reason, "at": moment}
                       for number, (account_id, reason) in enumerate(events, start=1)],
            "latest": len(events), "more": False}
    hosting_signin._request = lambda method, path, **kwargs: (
        200, page if "after=0" in path else {"events": [], "latest": len(events), "more": False})
    with happ.app_context():
        return hosting_signin.apply_signouts()


def _audit(happ, action):
    from bananachat import db

    with happ.app_context():
        return [dict(row) for row in db.query("SELECT actor_id, target, details FROM audit_log WHERE action=?",
                                              (action,))]


def test_a_deleted_portal_account_leaves_the_account_here_unlinked(happ, portal):  # noqa: F811
    from .test_hosting_signin import _link_of

    _make_user(happ, "keeps")
    _link(happ, "keeps", "acct-20")
    browser = happ.test_client()
    _hosting_sign_in(browser, portal, "acct-20", "keeps")
    assert _deliver(happ, ("acct-20", "deleted")) == 1
    assert _whoami(browser) is None
    assert _user(happ, "keeps") is not None and _link_of(happ, "keeps") is None
    (entry,) = _audit(happ, "hosting.account_unlinked")
    assert entry["actor_id"] is None and entry["target"] == "keeps"


def test_deleting_everywhere_deletes_the_account_here(happ, portal):  # noqa: F811
    _make_user(happ, "goes")
    _link(happ, "goes", "acct-21")
    browser = happ.test_client()
    _hosting_sign_in(browser, portal, "acct-21", "goes")
    _deliver(happ, ("acct-21", "deleted_everywhere"))
    assert _whoami(browser) is None
    assert _user(happ, "goes") is None
    assert [entry["target"] for entry in _audit(happ, "hosting.account_deleted")] == ["goes"]


def test_the_last_administrator_is_kept_unlinked(happ, portal):  # noqa: F811
    from bananachat import db

    from .test_hosting_signin import _link_of

    with happ.app_context():
        db.execute("UPDATE users SET role='user' WHERE role='admin'")
    _make_user(happ, "boss", role="admin")
    _link(happ, "boss", "acct-22")
    _deliver(happ, ("acct-22", "deleted_everywhere"))
    assert _user(happ, "boss") is not None and _link_of(happ, "boss") is None
    (entry,) = _audit(happ, "hosting.account_unlinked")
    assert "last admin" in entry["details"]


def test_an_account_linked_after_the_event_is_left_alone(happ, portal):  # noqa: F811
    from bananachat import db

    from .test_hosting_signin import _link_of

    _make_user(happ, "later")
    _link(happ, "later", "acct-23")
    with happ.app_context():
        db.execute("UPDATE hosting_links SET linked_at=? WHERE account_id='acct-23'", ("2999-01-01 00:00:00",))
    _deliver(happ, ("acct-23", "deleted_everywhere"))
    assert _user(happ, "later") is not None and _link_of(happ, "later") is not None


def test_other_reasons_only_end_sessions(happ, portal):  # noqa: F811
    from .test_hosting_signin import _link_of

    _make_user(happ, "stays_linked")
    _link(happ, "stays_linked", "acct-24")
    _deliver(happ, ("acct-24", "password_changed"), ("acct-24", "something_new"))
    assert _link_of(happ, "stays_linked") is not None
