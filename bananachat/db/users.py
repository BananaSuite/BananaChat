"""User accounts, preferences, login sessions, throttling and the audit log."""

from __future__ import annotations

import hashlib
import json
import math
import re
import secrets
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from bananachat import db
from bananachat.config import SUPPORTED_LANGUAGES

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
ROLES = ("user", "admin")

# ----- preferences ----------------------------------------------------------

FONT_SCALES = (0.85, 0.9, 1.0, 1.1, 1.2, 1.35)
# contrast: 0 standard, 1 high, 2 maximum. highlight: 0 off, 1 subtle, 2 strong, for bold and italic text,
# inline code, links and headings in answers at once. Version 32 converted the six contrast levels and the five
# highlighting choices of earlier releases (migrations/v32_simpler_appearance.py).
PREFERENCE_DEFAULTS = {
    "theme_mode": "default", "interface_language": "default", "font_scale": 1.0, "contrast": 0,
    "line_height": 0, "letter_spacing": 0, "reduce_motion": False, "sidebar_width": 250,
    "custom_bg": "", "custom_text": "", "custom_primary": "", "custom_secondary": "",
    "custom_accent": "", "custom_sidebar": "",
    "highlight": 0,
    "background_image": "",
    # Easter eggs this person wants (each also needs the site to offer it).
    "egg_mascot_motion": True, "egg_mascot_shades": True, "egg_konami": True,
}
EGG_KEYS = ("egg_mascot_motion", "egg_mascot_shades", "egg_konami")
BM_MODE_CONTROLS = ("site", "self", "admin")
COLOR_KEYS = ("custom_bg", "custom_text", "custom_primary", "custom_secondary", "custom_accent", "custom_sidebar")
# The five highlighting choices of releases before version 32 (one "highlight" level now).
LEGACY_SEMANTIC_KEYS = ("semantic_bold", "semantic_italic", "semantic_code", "semantic_link", "semantic_heading")
# The six contrast levels of releases before version 32 (0 standard, 1-4 more, 5 maximum) on today's three.
LEGACY_CONTRAST = {0: 0, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}
_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
_BACKGROUND = re.compile(r"^[0-9a-f]{32}\.jpe?g$")


def _int_in(value, low, high, default):
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if low <= number <= high else default


def clean_preferences(raw) -> dict:
    """Validate preferences on every read and write; unknown keys are dropped."""
    raw = raw if isinstance(raw, dict) else {}
    prefs = dict(PREFERENCE_DEFAULTS)
    if raw.get("theme_mode") in ("default", "dark", "light"):
        prefs["theme_mode"] = raw["theme_mode"]
    if raw.get("interface_language") == "default" or raw.get("interface_language") in SUPPORTED_LANGUAGES:
        prefs["interface_language"] = raw["interface_language"]
    try:
        scale = float(raw.get("font_scale", 1.0))
        if math.isfinite(scale):
            prefs["font_scale"] = min(FONT_SCALES, key=lambda option: abs(option - scale))
    except (TypeError, ValueError, OverflowError):
        pass
    if "highlight" in raw:
        prefs["contrast"] = _int_in(raw.get("contrast"), 0, 2, 0)
        prefs["highlight"] = _int_in(raw.get("highlight"), 0, 2, 0)
    else:  # stored or sent by a release before version 32
        prefs["contrast"] = LEGACY_CONTRAST[_int_in(raw.get("contrast"), 0, 5, 0)]
        prefs["highlight"] = max(_int_in(raw.get(key), 0, 2, 0) for key in LEGACY_SEMANTIC_KEYS)
    prefs["line_height"] = _int_in(raw.get("line_height"), 0, 2, 0)
    prefs["letter_spacing"] = _int_in(raw.get("letter_spacing"), 0, 2, 0)
    prefs["reduce_motion"] = raw.get("reduce_motion") is True or raw.get("reduce_motion") in (1, "1", "true")
    prefs["sidebar_width"] = _int_in(raw.get("sidebar_width"), 200, 420, PREFERENCE_DEFAULTS["sidebar_width"])
    for key in COLOR_KEYS:
        value = raw.get(key)
        prefs[key] = value.lower() if isinstance(value, str) and _HEX_COLOR.match(value) else ""
    for key in EGG_KEYS:
        if key in raw:
            prefs[key] = raw[key] is True or raw[key] in (1, "1", "true")
    background = raw.get("background_image")
    prefs["background_image"] = background if isinstance(background, str) and _BACKGROUND.match(background) else ""
    return prefs


def get_preferences(user_id: str) -> dict:
    value = db.scalar("SELECT accessibility FROM users WHERE id=?", (user_id,))
    try:
        return clean_preferences(json.loads(value) if value else {})
    except ValueError:
        return dict(PREFERENCE_DEFAULTS)


# ----- BM mode (the easy mode) ----------------------------------------------
#
# Either on for everyone (site_settings.bm_mode_global), or chosen per account (users.bm_mode). Who switches an
# account's BM mode: the site's rule (bm_mode_self_service: the person, or only administrators), unless an
# administrator decided for that account (users.bm_mode_control "self" or "admin").

def _column(row, name, default):
    try:
        value = row[name]
    except (IndexError, KeyError, TypeError):
        return default
    return default if value is None else value


def bm_mode(user, settings: dict | None) -> bool:
    """Whether BM mode is on for *user* (a users row; None for visitors, who never get it)."""
    if user is None:
        return False
    if (settings or {}).get("bm_mode_global"):
        return True
    return bool(_column(user, "bm_mode", 0))


def bm_mode_switchable(user, settings: dict | None) -> bool:
    """Whether *user* may switch BM mode on and off themselves."""
    settings = settings or {}
    if user is None or settings.get("bm_mode_global"):
        return False
    control = _column(user, "bm_mode_control", "site")
    if control == "site":
        return bool(settings.get("bm_mode_self_service", 1))
    return control == "self"


def set_bm_mode(user_id: str, on: bool) -> int:
    return db.execute("UPDATE users SET bm_mode=? WHERE id=?", (int(bool(on)), user_id)).rowcount


def set_bm_mode_control(user_id: str, control: str) -> int:
    if control not in BM_MODE_CONTROLS:
        raise ValueError("Unknown BM mode control.")
    return db.execute("UPDATE users SET bm_mode_control=? WHERE id=?", (control, user_id)).rowcount


def set_bm_mode_all(on: bool) -> int:
    """Turn BM mode on or off for every account (who may switch it keeps its own rule)."""
    return db.execute("UPDATE users SET bm_mode=? WHERE bm_mode<>?", (int(bool(on)), int(bool(on)))).rowcount


def easter_eggs(prefs: dict, settings: dict | None) -> dict:
    """``{egg: on}`` for each easter egg: offered by the site and wanted by this person."""
    settings = settings or {}
    return {egg: bool(settings.get(f"easter_{egg}", 1)) and bool(prefs.get(f"egg_{egg}", True))
            for egg in ("mascot_motion", "mascot_shades", "konami")}


def save_preferences(user_id: str, prefs: dict) -> dict:
    cleaned = clean_preferences(prefs)
    db.execute("UPDATE users SET accessibility=? WHERE id=?", (json.dumps(cleaned), user_id))
    return cleaned


# ----- accounts -------------------------------------------------------------

def get(user_id: str):
    return db.one("SELECT * FROM users WHERE id=?", (user_id,)) if user_id else None


def get_by_username(username: str):
    return db.one("SELECT * FROM users WHERE username=?", (username,)) if username else None


def _new_id() -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(secrets.choice(alphabet) for _ in range(12))


def create(username: str, password_hash: str, *, role: str = "user", invite_code: str | None = None,
           password_set: bool = True) -> str:
    """Insert a user; must run inside ``db.transaction()`` when combined with other writes.

    *password_set* is False for an account whose password nobody knows (made through BananaWiki Hosting).
    """
    if role not in ROLES:
        raise ValueError("Unknown role.")
    for _ in range(5):
        user_id = _new_id()
        if not db.one("SELECT 1 FROM users WHERE id=?", (user_id,)):
            db.execute("INSERT INTO users (id, username, password, role, invite_code, created_at, password_set) "
                       "VALUES (?,?,?,?,?,?,?)",
                       (user_id, username, password_hash, role, invite_code, db.now(), 1 if password_set else 0))
            return user_id
    raise RuntimeError("Could not allocate a user id.")


def list_page(limit: int = 50, offset: int = 0, search: str = ""):
    params: list = []
    where = ""
    if search:
        where = "WHERE u.username LIKE ? ESCAPE '\\'"
        params.append("%" + _escape_like(search) + "%")
    return db.query(
        "SELECT u.*, q.window_tokens AS quota_tokens, q.window_slow_tokens AS quota_slow_tokens, "
        "l.speed AS limit_speed, EXISTS(SELECT 1 FROM user_two_step t WHERE t.user_id=u.id) AS two_step "
        "FROM users u LEFT JOIN user_limit_overrides q ON q.user_id=u.id AND q.pool='api' "
        f"LEFT JOIN user_limits l ON l.user_id=u.id {where} "
        "ORDER BY u.created_at DESC, u.username LIMIT ? OFFSET ?", (*params, limit, offset))


def count(search: str = "") -> int:
    if search:
        return db.scalar("SELECT COUNT(*) FROM users WHERE username LIKE ? ESCAPE '\\'",
                         ("%" + _escape_like(search) + "%",), 0)
    return db.scalar("SELECT COUNT(*) FROM users", default=0)


def count_active_admins() -> int:
    return db.scalar("SELECT COUNT(*) FROM users WHERE role='admin' AND suspended=0", default=0)


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class AuthenticationChanged(ValueError):
    """The credentials or login session verified by a request have been revoked."""


@contextmanager
def verified_credentials(user_id: str, password_hash: str, id_hash: str | None):
    """Lock an account mutation to the password and session already verified.

    Hash verification can run outside the write transaction; the action itself
    must run inside this context to respect concurrent resets and revocation.
    """
    with db.transaction():
        current = get(user_id)
        live = id_hash and db.one(
            "SELECT 1 FROM auth_sessions WHERE user_id=? AND id_hash=? AND expires_at>?",
            (user_id, id_hash, db.now()))
        if current is None or current["password"] != password_hash or not live or is_suspended(current):
            raise AuthenticationChanged("The verified credentials or session have changed.")
        yield current


def set_password(user_id: str, password_hash: str, *, keep_session: str | None = None,
                 expected_password: str | None = None) -> None:
    """Change a password and end every other login session of the account.

    Account self-service supplies the hash it verified. Check it and the retained
    session under the same lock as the update so revocation cannot be undone by
    an in-flight password change. Administrator resets need no old password.
    """
    guard = (verified_credentials(user_id, expected_password, keep_session)
             if expected_password is not None else db.transaction())
    with guard:
        db.execute("UPDATE users SET password=?, password_set=1 WHERE id=?", (password_hash, user_id))
        revoke_sessions(user_id, except_hash=keep_session)


def has_password(user) -> bool:
    """False for an account made through BananaWiki Hosting that never set a password of its own."""
    try:
        return bool(user["password_set"])
    except (IndexError, KeyError):
        return True


def set_role(user_id: str, role: str) -> None:
    """Change a role; refuses to remove the last active administrator."""
    if role not in ROLES:
        raise ValueError("Unknown role.")
    with db.transaction():
        current = get(user_id)
        if current is None:
            raise LookupError("User not found.")
        if current["role"] == "admin" and role != "admin" and not current["suspended"] and count_active_admins() <= 1:
            raise ValueError("The last administrator cannot be demoted.")
        db.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))


def suspend(user_id: str, until: datetime | None = None) -> None:
    """Suspend an account: its sessions end, and the answers and agent tasks it runs are asked to stop.

    As for :func:`delete`, the run, in whichever process, sees the request at its next supervisor tick.
    """
    from bananachat.db import agents as agents_db

    with db.transaction():
        current = get(user_id)
        if current is None:
            raise LookupError("User not found.")
        if current["role"] == "admin" and not current["suspended"] and count_active_admins() <= 1:
            raise ValueError("The last administrator cannot be suspended.")
        # last_suspension_at: tier promotion asks for some time without a suspension.
        db.execute("UPDATE users SET suspended=1, suspended_until=?, last_suspension_at=? WHERE id=?",
                   (db.timestamp(until) if until else None, db.now(), user_id))
        revoke_sessions(user_id)
        _stop_streams(user_id)
        agents_db.request_stop_for_user(user_id)


def unsuspend(user_id: str) -> None:
    db.execute("UPDATE users SET suspended=0, suspended_until=NULL, last_suspension_at=? WHERE id=? AND suspended=1",
               (db.now(), user_id))


def is_suspended(user) -> bool:
    """True while a suspension is in force (timed suspensions lapse by themselves)."""
    if not user or not user["suspended"]:
        return False
    until = db.parse_timestamp(user["suspended_until"])
    if user["suspended_until"] and until is None:
        return True
    return until is None or until > datetime.now(timezone.utc)


def suspended_or_gone(user_id: str) -> bool:
    """True when the account was deleted or is suspended: work it started must stop."""
    user = get(user_id)
    return user is None or is_suspended(user)


def lift_expired_suspension(user) -> bool:
    """Clear a lapsed timed suspension atomically. Returns True when lifted."""
    if not user or not user["suspended"] or is_suspended(user):
        return False
    cursor = db.execute("UPDATE users SET suspended=0, suspended_until=NULL, last_suspension_at=suspended_until "
                        "WHERE id=? AND suspended=1 AND suspended_until=?", (user["id"], user["suspended_until"]))
    return cursor.rowcount == 1


def delete(user_id: str) -> None:
    """Delete an account and everything it owns; refuses the last administrator.

    Answers it is generating are asked to stop: their leases (``active_streams``) outlive the
    account's chats, and the run, in whichever process, sees the request. Its agent tasks are
    deleted with it, so their runs lose their lease and stop at the next check.
    """
    with db.transaction():
        current = get(user_id)
        if current is None:
            return
        if current["role"] == "admin" and not current["suspended"] and count_active_admins() <= 1:
            raise ValueError("The last administrator cannot be deleted.")
        _stop_streams(user_id)
        db.execute("DELETE FROM users WHERE id=?", (user_id,))


def _stop_streams(user_id: str) -> None:
    """Ask the account's running chat answers to stop (their leases name the account or one of its chats)."""
    db.execute("UPDATE active_streams SET stop_requested=1 WHERE user_id=? OR session_id IN "
               "(SELECT id FROM chat_sessions WHERE user_id=?)", (user_id, user_id))


def touch_login(user_id: str) -> None:
    db.execute("UPDATE users SET last_login_at=? WHERE id=?", (db.now(), user_id))


# ----- login sessions -------------------------------------------------------

def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# Live login sessions per account; signing in once more ends the one used least recently.
MAX_SESSIONS_PER_ACCOUNT = 50


def create_session(user_id: str, days: int, *, user_agent: str = "", ip_address: str = "",
                   acting: dict | None = None, keep_signed_in: bool = True, via_hosting: bool = False) -> str:
    """Start a login session; returns the raw token for the cookie.

    An account keeps at most :data:`MAX_SESSIONS_PER_ACCOUNT` sessions: the ones used least recently end.
    *acting* (``{"sub", "name", "until"}``, ``until`` an aware datetime) marks a session a hosting
    administrator opened while acting as the account: it ends at ``until``, whatever *days* says.
    """
    token = secrets.token_urlsafe(32)
    expires = db.now(timedelta(days=days))
    acting_values = (None, None, None)
    if acting is not None:
        until = db.timestamp(acting["until"])
        expires = min(expires, until)
        acting_values = (str(acting["sub"])[:64], str(acting["name"] or "")[:200], until)
    with db.transaction():
        db.execute(
            "INSERT INTO auth_sessions (id_hash, user_id, created_at, last_seen_at, expires_at, user_agent, "
            "ip_address, acting_sub, acting_name, acting_until, keep_signed_in, via_hosting) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (_hash(token), user_id, db.now(), db.now(), expires, user_agent[:300], ip_address[:64], *acting_values,
             1 if keep_signed_in else 0, 1 if via_hosting or acting is not None else 0),
        )
        db.execute("DELETE FROM auth_sessions WHERE user_id=? AND id_hash NOT IN (SELECT id_hash FROM auth_sessions "
                   "WHERE user_id=? AND expires_at>? ORDER BY last_seen_at DESC, rowid DESC LIMIT ?)",
                   (user_id, user_id, db.now(), MAX_SESSIONS_PER_ACCOUNT))
    return token


def move_session(token: str, *, user_agent: str, started_before: float) -> str | None:
    """Re-issue a session signed in before *started_before* (Unix time) under a new token, once.

    For the session cookie's move to its ``__Host-`` name. The browser must identify itself as the one
    that signed in; a copy of the cookie in another browser ends the session instead, and after a move
    the old token no longer works, so a saved copy cannot be planted anywhere. Browsers of one make and
    version send the same User-Agent, so one session per account and User-Agent moves: the account's
    other sessions signed in before *started_before* from that User-Agent end, and several saved
    cookies of one account cannot sign several look-alike browsers in. The moved session counts as not
    recently confirmed. Returns the new token, or None.
    """
    if not token or len(token) > 128:
        return None
    with db.transaction():
        row = db.one("SELECT id_hash, user_id, created_at, user_agent FROM auth_sessions "
                     "WHERE id_hash=? AND expires_at>?", (_hash(token), db.now()))
        started = db.parse_timestamp(row["created_at"]) if row else None
        if started is None or started.timestamp() >= started_before:
            return None
        if (row["user_agent"] or "") != (user_agent or "")[:300]:
            db.execute("DELETE FROM auth_sessions WHERE id_hash=?", (row["id_hash"],))
            return None
        for other in db.query("SELECT id_hash, created_at FROM auth_sessions WHERE user_id=? AND id_hash<>? "
                              "AND COALESCE(user_agent, '')=?", (row["user_id"], row["id_hash"], row["user_agent"] or "")):
            other_started = db.parse_timestamp(other["created_at"])
            if other_started is None or other_started.timestamp() < started_before:
                db.execute("DELETE FROM auth_sessions WHERE id_hash=?", (other["id_hash"],))
        fresh = secrets.token_urlsafe(32)
        db.execute("UPDATE auth_sessions SET id_hash=?, verified_at=NULL, hosting_confirmed_at=NULL WHERE id_hash=?",
                   (_hash(fresh), row["id_hash"]))
        return fresh


def load_session(token: str):
    """Return ``(session_row, user_row)`` for a live session token, else ``(None, None)``."""
    if not token or len(token) > 128:
        return None, None
    row = db.one("SELECT s.id_hash, s.user_id, s.last_seen_at, s.expires_at, s.created_at, s.user_agent, "
                 "s.acting_sub, s.acting_name, s.acting_until, s.keep_signed_in "
                 "FROM auth_sessions s WHERE s.id_hash=? AND s.expires_at>?", (_hash(token), db.now()))
    if row is None:
        return None, None
    user = get(row["user_id"])
    return (row, user) if user else (None, None)


# How often a session's last activity is written: every five minutes, or every half minute for a session that
# ends after some minutes without activity, so that it ends on time.
REFRESH_EVERY = timedelta(minutes=5)
IDLE_REFRESH_EVERY = timedelta(seconds=30)
# The page reports activity at most once a minute, so the recorded activity may be up to that much older than
# the last key press: a page that saw nobody for the whole time ends a session idle for this much less.
IDLE_GRACE = timedelta(seconds=75)


def idle_for(session_row) -> timedelta:
    """How long ago the session's last activity was recorded."""
    seen = db.parse_timestamp(session_row["last_seen_at"])
    return datetime.now(timezone.utc) - seen if seen else timedelta(0)


def refresh_session(session_row, days: int, *, every: timedelta = REFRESH_EVERY) -> None:
    """Record activity and slide the expiry forward, at most once per *every*; never past the end of acting
    (``acting_until``)."""
    seen = db.parse_timestamp(session_row["last_seen_at"])
    if seen and datetime.now(timezone.utc) - seen < every:
        return
    expires = db.now(timedelta(days=days))
    db.execute("UPDATE auth_sessions SET last_seen_at=?, "
               "expires_at=CASE WHEN acting_until IS NOT NULL AND acting_until<? THEN acting_until ELSE ? END "
               "WHERE id_hash=?", (db.now(), expires, expires, session_row["id_hash"]))


def end_session(token: str) -> None:
    """End one login session and retire the account's previous-release cookies."""
    if not token:
        return
    id_hash = _hash(token)
    with db.transaction():
        row = db.one("SELECT user_id FROM auth_sessions WHERE id_hash=?", (id_hash,))
        if row:
            revoke_session(row["user_id"], id_hash)


def session_hash(token: str) -> str:
    return _hash(token)


def list_sessions(user_id: str):
    return db.query("SELECT id_hash, created_at, last_seen_at, expires_at, user_agent, ip_address "
                    "FROM auth_sessions WHERE user_id=? AND expires_at>? ORDER BY last_seen_at DESC",
                    (user_id, db.now()))


def revoke_session(user_id: str, id_hash: str) -> bool:
    """End one session without letting an old cookie recreate it.

    Old cookies have an account-wide version, so all unconverted cookies for
    this account must be retired. Other server-side sessions stay valid.
    """
    with db.transaction():
        removed = db.execute("DELETE FROM auth_sessions WHERE user_id=? AND id_hash=?",
                             (user_id, id_hash)).rowcount == 1
        if removed:
            db.execute("UPDATE users SET session_version=session_version+1 WHERE id=?", (user_id,))
        return removed


def revoke_sessions(user_id: str, *, except_hash: str | None = None, keep_devices: bool = False) -> None:
    """End the account's login sessions (all, or all but one), including previous-release cookies.

    The account's device cookies stop counting too (``security.device_cookie_nonce``): every caller
    is a security event (a new password, a suspension, a two-step change). With *keep_devices* (signing
    out everywhere else, which needs no password) they keep counting: a device cookie grants no access,
    only its browser's own budget of failed sign-ins, and retiring them from a stolen session would put
    the owner's browsers in the budget strangers can fill.
    """
    with db.transaction():
        # Those cookies carry no session token; a new session version retires them.
        db.execute("UPDATE users SET session_version=session_version+1"
                   + ("" if keep_devices else ", device_epoch=NULL") + " WHERE id=?", (user_id,))
        if except_hash:
            db.execute("DELETE FROM auth_sessions WHERE user_id=? AND id_hash<>?", (user_id, except_hash))
        else:
            db.execute("DELETE FROM auth_sessions WHERE user_id=?", (user_id,))


def mark_session_verified(id_hash: str | None) -> None:
    """Record that this login session just proved its password or code (see :func:`session_verified_within`)."""
    if id_hash:
        db.execute("UPDATE auth_sessions SET verified_at=? WHERE id_hash=?", (db.now(), id_hash))


def mark_session_hosting_confirmed(id_hash: str | None) -> None:
    """Record that this login session just confirmed with a fresh BananaWiki Hosting sign-in.

    It counts as a confirmation for the administrator actions too (``verified_at``).
    """
    if id_hash:
        now = db.now()
        db.execute("UPDATE auth_sessions SET verified_at=?, hosting_confirmed_at=? WHERE id_hash=?",
                   (now, now, id_hash))


def session_hosting_confirmed_within(id_hash: str | None, seconds: int) -> bool:
    """True when the session confirmed with BananaWiki Hosting in the last *seconds*."""
    if not id_hash:
        return False
    return bool(db.one("SELECT 1 FROM auth_sessions WHERE id_hash=? AND expires_at>? AND hosting_confirmed_at>?",
                       (id_hash, db.now(), db.now(-timedelta(seconds=seconds)))))


def session_alive(id_hash: str | None, user_id: str) -> bool:
    """True while the login session *id_hash* of *user_id* exists and has not expired."""
    if not id_hash:
        return False
    return bool(db.one("SELECT 1 FROM auth_sessions WHERE id_hash=? AND user_id=? AND expires_at>?",
                       (id_hash, user_id, db.now())))


def session_verified_within(id_hash: str | None, seconds: int) -> bool:
    """True when the session signed in or confirmed its password or code in the last *seconds*.

    Sessions created before schema version 24, or upgraded from an older
    release's cookie, have never confirmed anything here.
    """
    if not id_hash:
        return False
    return bool(db.one("SELECT 1 FROM auth_sessions WHERE id_hash=? AND expires_at>? AND verified_at>?",
                       (id_hash, db.now(), db.now(-timedelta(seconds=seconds)))))


def purge_expired_sessions() -> int:
    return db.execute("DELETE FROM auth_sessions WHERE expires_at<=?", (db.now(),)).rowcount


# ----- sliding-window rate limits -------------------------------------------

def hit(key: str, limit: int, window_seconds: int, *, record: bool = True) -> bool:
    """Record one event for *key*; return False when *limit* is already reached."""
    if limit <= 0:
        return False
    since = db.now(-timedelta(seconds=window_seconds))
    with db.transaction():
        used = db.scalar("SELECT COUNT(*) FROM rate_limit_hits WHERE key=? AND hit_at>?", (key, since), 0)
        if used >= limit:
            return False
        if record:
            db.execute("INSERT INTO rate_limit_hits (key, hit_at) VALUES (?, ?)", (key, db.now()))
    return True


def reserve(limits, window_seconds: int) -> list[int] | None:
    """Record one event for every ``(key, limit)`` pair, or none when any limit is reached.

    A ``(key, limit, window)`` triple counts over its own window instead of
    *window_seconds* (at most a day: older events are purged). Check and
    record happen under one write lock, so parallel requests cannot all pass
    the check before any of them is counted. Returns the recorded rows for
    :func:`release`, or None when refused.
    """
    with db.transaction():
        for key, limit, *window in limits:
            since = db.now(-timedelta(seconds=window[0] if window else window_seconds))
            if limit <= 0 or db.scalar("SELECT COUNT(*) FROM rate_limit_hits WHERE key=? AND hit_at>?",
                                       (key, since), 0) >= limit:
                return None
        return [db.execute("INSERT INTO rate_limit_hits (key, hit_at) VALUES (?, ?)", (key, db.now())).lastrowid
                for key, *_ in limits]


def renew(hit_ids) -> None:
    """Count events recorded by :func:`reserve` from now (a mark held while something runs)."""
    hit_ids = [int(hit_id) for hit_id in hit_ids or ()]
    if hit_ids:
        db.execute(f"UPDATE rate_limit_hits SET hit_at=? WHERE id IN ({','.join('?' * len(hit_ids))})",
                   (db.now(), *hit_ids))


def release(hit_ids) -> None:
    """Forget events recorded by :func:`reserve` (the attempt turned out not to count)."""
    hit_ids = [int(hit_id) for hit_id in hit_ids or ()]
    if hit_ids:
        db.execute(f"DELETE FROM rate_limit_hits WHERE id IN ({','.join('?' * len(hit_ids))})", tuple(hit_ids))


def record_hits(key: str, count: int) -> None:
    """Record *count* events for *key* at once (time spent, counted in steps)."""
    if count > 0:
        with db.transaction():
            db.executemany("INSERT INTO rate_limit_hits (key, hit_at) VALUES (?, ?)", [(key, db.now())] * count)


def count_hits(key: str, window_seconds: int) -> int:
    since = db.now(-timedelta(seconds=window_seconds))
    return db.scalar("SELECT COUNT(*) FROM rate_limit_hits WHERE key=? AND hit_at>?", (key, since), 0)


def clear_hits(key: str) -> None:
    db.execute("DELETE FROM rate_limit_hits WHERE key=?", (key,))


def purge_rate_limits(max_window_seconds: int = 86400) -> None:
    cutoff = db.now(-timedelta(seconds=max_window_seconds))
    db.execute("DELETE FROM rate_limit_hits WHERE hit_at<?", (cutoff,))
    db.execute("DELETE FROM login_attempts WHERE attempted_at<?", (cutoff,))


# ----- audit log ------------------------------------------------------------

def audit(actor, action: str, target: str = "", details: dict | str | None = None, ip_address: str = "", *,
          acting: dict | None = None) -> None:
    """Record an administrative or security-relevant action.

    An action of the signed-in account in a session a hosting administrator opened while acting as it is
    recorded as "<administrator> on behalf of <account>", with the administrator's portal account id;
    *acting* (``{"acting_sub", "acting_name"}``) says so for a session that is not the request's yet.
    """
    actor_name = actor["username"] if actor else ""
    acting = acting if acting is not None and actor is not None else _acting_session(actor)
    if acting is not None:
        actor_name = f"{acting['acting_name'] or acting['acting_sub']} (BananaWiki Hosting) on behalf of {actor_name}"
        extra = {"acting_admin": acting["acting_name"] or "", "acting_admin_sub": acting["acting_sub"]}
        if details is None or isinstance(details, dict):
            details = {**(details or {}), **extra}
        else:
            details = {"details": details, **extra}
    if isinstance(details, dict):
        details = json.dumps(details, ensure_ascii=False, sort_keys=True, default=str)
    db.execute(
        "INSERT INTO audit_log (actor_id, actor_name, action, target, details, ip_address, created_at) "
        "VALUES (?,?,?,?,?,?,?)",
        (actor["id"] if actor else None, actor_name[:200], action[:80], str(target)[:200],
         (details or "")[:4000], ip_address[:64], db.now()),
    )


def _acting_session(actor):
    """The request's login session when it is an acting administrator's session of *actor*, else None."""
    if actor is None:
        return None
    from flask import g, has_app_context

    if not has_app_context():
        return None
    row, user = g.get("auth_session"), g.get("user")
    if row is None or user is None or user["id"] != actor["id"]:
        return None
    try:
        return row if row["acting_sub"] else None
    except (IndexError, KeyError):
        return None


def list_audit(limit: int = 100, offset: int = 0, action: str = ""):
    if action:
        return db.query("SELECT * FROM audit_log WHERE action=? ORDER BY id DESC LIMIT ? OFFSET ?",
                        (action, limit, offset))
    return db.query("SELECT * FROM audit_log ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))


def count_audit(action: str = "") -> int:
    if action:
        return db.scalar("SELECT COUNT(*) FROM audit_log WHERE action=?", (action,), 0)
    return db.scalar("SELECT COUNT(*) FROM audit_log", default=0)
