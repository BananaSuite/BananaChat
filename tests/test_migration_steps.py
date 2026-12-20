"""The upgrade steps from BananaChat 1.8.0 (schema 29), each run on a database 1.8.0 wrote.

``database_at(path, version)`` loads ``fixtures/bananachat_1.8.0.sql`` and runs the steps up to *version*, so
a test can add the rows a step converts and run that step alone. Every step must be safe to run twice.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from bananachat.db.migrations import APPLICATION_ID, BASELINE, MIGRATIONS, SCHEMA_VERSION
from bananachat.db.migrations.v31_easter_eggs import upgrade as v31
from bananachat.db.migrations.v32_simpler_appearance import upgrade as v32
from bananachat.db.migrations.v33_hosting_signin_round3 import upgrade as v33
from bananachat.db.migrations.v34_announcement_text import upgrade as v34
from sqlite_migrations import apply_migrations

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "bananachat_1.8.0.sql"


def database_at(path, version):
    conn = sqlite3.connect(path)
    conn.isolation_level = None
    conn.executescript(FIXTURE.read_text())
    assert conn.execute("PRAGMA user_version").fetchone()[0] == BASELINE
    upgrade_to(conn, version)
    return conn


def upgrade_to(conn, version):
    apply_migrations(conn, APPLICATION_ID, MIGRATIONS[:version - BASELINE], baseline=BASELINE)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == version


def healthy(conn):
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_the_steps_are_numbered_from_the_1_8_0_schema():
    assert BASELINE == 29 and SCHEMA_VERSION == BASELINE + len(MIGRATIONS)
    for version, step in ((31, v31), (32, v32), (33, v33), (34, v34)):
        assert MIGRATIONS[version - BASELINE - 1] is step, f"MIGRATIONS[i] upgrades {BASELINE} + i to the next"


def test_everything_1_8_0_stored_survives_every_step_twice(tmp_path):
    with closing(database_at(tmp_path / "chat.db", SCHEMA_VERSION)) as conn:
        counts = {table: conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]  # noqa: S608
                  for table in ("users", "chat_sessions", "chat_messages", "ai_models", "api_tokens")}
        for step in MIGRATIONS:
            step(conn)
        assert counts == {table: conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]  # noqa: S608
                          for table in counts}
        assert counts["users"] == 2 and counts["chat_messages"] == 4
        healthy(conn)


# 31: easter eggs the administrator designs.

def test_v31_keeps_the_switches_and_starts_with_the_default_egg(tmp_path):
    with closing(database_at(tmp_path / "chat.db", 30)) as conn:
        conn.execute("UPDATE site_settings SET site_name='Existing', easter_konami=0, easter_mascot_shades=0")
        upgrade_to(conn, 31)
        assert conn.execute("SELECT site_name, easter_konami, easter_mascot_shades, easter_egg_configs "
                            "FROM site_settings").fetchone() == ("Existing", 0, 0, None)
        assert conn.execute("SELECT COUNT(*) FROM easter_egg_finds").fetchone() == (0,)
        v31(conn)
        healthy(conn)


def test_finds_are_one_per_egg_and_go_with_the_account(tmp_path):
    with closing(database_at(tmp_path / "chat.db", SCHEMA_VERSION)) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("INSERT INTO users(id,username,password) VALUES ('ann','ann','fixture'), ('ben','ben','fixture')")
        conn.execute("INSERT INTO easter_egg_finds VALUES ('ann','konami','2026-11-24 10:00:00'), "
                     "('ann','party','2026-11-24 10:01:00'), ('ben','konami','2026-11-24 10:02:00')")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO easter_egg_finds VALUES ('ann','konami','2026-11-24 11:00:00')")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO easter_egg_finds VALUES ('nobody','konami','2026-11-24 11:00:00')")
        conn.execute("DELETE FROM users WHERE id='ann'")
        assert conn.execute("SELECT user_id, egg_id FROM easter_egg_finds").fetchall() == [("ben", "konami")]


# 32: six contrast levels and five highlighting choices become three of each, never lower than chosen.

BEFORE = {
    "ann": {"theme_mode": "light", "contrast": 0, "font_scale": 1.1, "semantic_bold": 0, "semantic_italic": 0,
            "semantic_code": 0, "semantic_link": 0, "semantic_heading": 0, "letter_spacing": 2},
    "ben": {"contrast": 1, "semantic_code": 1},
    "cat": {"contrast": 4, "semantic_bold": 1, "semantic_heading": 2},
    "dan": {"contrast": 5, "semantic_link": "2"},
    "eve": {"contrast": "x", "semantic_code": 7},
}
AFTER = {
    "ann": {"theme_mode": "light", "contrast": 0, "font_scale": 1.1, "letter_spacing": 2, "highlight": 0},
    "ben": {"contrast": 1, "highlight": 1},
    "cat": {"contrast": 1, "highlight": 2},
    "dan": {"contrast": 2, "highlight": 2},
    "eve": {"contrast": 0, "highlight": 0},
}


def _prefs(conn):
    return {user_id: json.loads(stored) for user_id, stored in
            conn.execute("SELECT id, accessibility FROM users WHERE id IN ('ann','ben','cat','dan','eve')")}


def test_v32_keeps_at_least_the_chosen_contrast_and_highlighting(tmp_path):
    with closing(database_at(tmp_path / "chat.db", 31)) as conn:
        for name, prefs in BEFORE.items():
            conn.execute("INSERT INTO users(id,username,password,accessibility) VALUES (?,?,?,?)",
                         (name, name, "fixture", json.dumps(prefs)))
        conn.execute("INSERT INTO users(id,username,password,accessibility) VALUES ('fay','fay','fixture',NULL), "
                     "('gil','gil','fixture','not json'), ('hal','hal','fixture','[1, 2]')")
        upgrade_to(conn, 32)
        assert _prefs(conn) == AFTER
        # Values it cannot read stay as they were (they read as the defaults, as before).
        assert conn.execute("SELECT accessibility FROM users WHERE id IN ('fay','gil','hal') ORDER BY id").fetchall() \
            == [(None,), ("not json",), ("[1, 2]",)]
        v32(conn)  # converted preferences are left alone
        assert _prefs(conn) == AFTER
        healthy(conn)


def test_converted_preferences_read_back_unchanged():
    from bananachat.db import users

    for prefs in AFTER.values():
        cleaned = users.clean_preferences(prefs)
        assert (cleaned["contrast"], cleaned["highlight"]) == (prefs["contrast"], prefs["highlight"])
        assert not any(key.startswith("semantic_") for key in cleaned)


# 33: accounts made through E-PEEL have no password of their own until one was set.

def _audit(conn, action, target, details=None):
    conn.execute("INSERT INTO audit_log(actor_id, actor_name, action, target, details, ip_address, created_at) "
                 "VALUES (NULL, '', ?, ?, ?, '', '2026-01-01 00:00:00')",
                 (action, target, json.dumps(details, sort_keys=True) if details else ""))


def test_v33_accounts_made_through_hosting_have_no_password_until_one_was_set(tmp_path):
    with closing(database_at(tmp_path / "chat.db", 32)) as conn:
        for name in ("ann", "ben", "cat", "dan"):
            conn.execute("INSERT INTO users(id,username,password) VALUES (?,?,'fixture')", (name, name))
        # ann and ben were made by a first hosting sign-in; ben set a password since, cat connected an existing
        # account, dan was made by an administrator who later reset its password.
        _audit(conn, "auth.hosting_link", "ann", {"via": "new account", "portal_username": "ann"})
        _audit(conn, "auth.hosting_link", "ben", {"via": "new account", "portal_username": "ben"})
        _audit(conn, "account.password_change", "ben")
        _audit(conn, "auth.hosting_link", "cat", {"via": "existing account", "portal_username": "cat"})
        _audit(conn, "auth.hosting_link", "dan", {"via": "new account", "portal_username": "dan"})
        _audit(conn, "admin.user_password", "dan")
        conn.execute("DELETE FROM auth_sessions")
        conn.execute("INSERT INTO auth_sessions(id_hash,user_id,created_at,last_seen_at,expires_at) "
                     "VALUES ('h','ann','2026-01-01','2026-01-01','2099-01-01')")
        upgrade_to(conn, 33)
        expected = [("ann", 0), ("ben", 1), ("cat", 1), ("dan", 1)]
        query = "SELECT id, password_set FROM users WHERE id IN ('ann','ben','cat','dan') ORDER BY id"
        assert conn.execute(query).fetchall() == expected
        # The accounts 1.8.0 already had keep their passwords.
        assert conn.execute("SELECT DISTINCT password_set FROM users WHERE username IN ('admin','alice')"
                            ).fetchall() == [(1,)]
        assert conn.execute("SELECT hosting_confirmed_at, acting_sub, acting_name, acting_until FROM auth_sessions"
                            ).fetchall() == [(None, None, None, None)]
        assert conn.execute("SELECT hosting_allow_acting, hosting_lookup_token FROM site_settings").fetchall() \
            == [(1, None)]
        v33(conn)
        assert conn.execute(query).fetchall() == expected
        healthy(conn)


# 34: the announcement shows whenever it has a text; a switched-off text is emptied.

def _banner(conn):
    return conn.execute("SELECT warning_banner_enabled, warning_banner_message FROM site_settings").fetchone()


def test_v34_a_switched_off_announcement_stays_hidden_and_a_shown_one_stays(tmp_path):
    with closing(database_at(tmp_path / "chat.db", 33)) as conn:
        conn.execute("UPDATE site_settings SET warning_banner_enabled=0, warning_banner_message='Kept for later'")
        upgrade_to(conn, 34)
        assert _banner(conn) == (0, "")
        conn.execute("UPDATE site_settings SET warning_banner_enabled=1, warning_banner_message='Slow today'")
        v34(conn)
        assert _banner(conn) == (1, "Slow today")
        conn.execute("UPDATE site_settings SET warning_banner_enabled=1, warning_banner_message='  '")
        v34(conn)
        assert _banner(conn)[0] == 0
