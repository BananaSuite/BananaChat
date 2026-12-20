"""Version 36: remove what BananaChat no longer uses.

* The music programme (``music_tracks``, its settings and the users' participation).
* The community board for quota requests (``quota_request_votes``, its settings and the requests' voting
  columns). Requests still waiting for the community wait for an administrator.
* BM mode (its settings and the per-account switches) and the mascot's animation switch.
* Settings of the credit-based limits that version 9 replaced with tokens.

Nothing a user sees changes apart from the removed features.

Earlier versions only added. Dropping is safe here because the lifecycle manager of older releases, which
reads the database while it restores a backup, reads only ``ai_models`` and ``model_pull_jobs``.
"""

import sqlite3

TABLES = ("music_tracks", "quota_request_votes")
SETTINGS = (
    "music_enabled", "music_visible", "music_opt_in_allowed", "music_opt_out_allowed", "music_credit_multiplier",
    "music_playback_mode", "music_bonus_mode", "music_bonus_fixed_credits", "music_bonus_fixed_slow",
    "music_bonus_fixed_tokens", "music_bonus_fixed_slow_tokens", "music_bonus_fixed_weekly_tokens",
    "community_quota_enabled", "community_kinds", "community_min_supporters", "community_approval_percent",
    "community_coverage_percent", "community_hours", "community_boost_hours", "community_min_account_days",
    "community_max_pledge_percent",
    "bm_mode_global", "bm_mode_self_service", "easter_mascot_motion",
    "api_rpm", "chat_rpm", "default_daily_credits", "default_slow_credits", "slow_credits_enabled",
    "chat_daily_limit_enabled", "chat_daily_credits", "chat_daily_slow_credits", "quota_auto_approve_max_credits",
    "quota_auto_approve_max_slow_credits", "quota_auto_approve_max_weekly_credits",
    "quota_auto_approve_max_slow_tokens",
)
COLUMNS = {
    "site_settings": SETTINGS,
    "users": ("music_opted_in", "music_forced", "bm_mode", "bm_mode_control"),
    "quota_requests": ("community", "community_until", "community_closed_at", "boost_ends_at"),
}


def _quote(name):
    return '"' + name.replace('"', '""') + '"'


def _drop_columns(conn, table, columns):
    existing = {row[1] for row in conn.execute(f"PRAGMA table_info({_quote(table)})")}
    for column in columns:
        if column not in existing:
            continue
        for (index,) in conn.execute("SELECT name FROM pragma_index_list(?) WHERE origin = 'c'", (table,)).fetchall():
            if column in {row[2] for row in conn.execute(f"PRAGMA index_info({_quote(index)})")}:
                conn.execute(f"DROP INDEX {_quote(index)}")
        conn.execute(f"ALTER TABLE {_quote(table)} DROP COLUMN {_quote(column)}")


def upgrade(conn: sqlite3.Connection) -> None:
    for table in TABLES:
        conn.execute(f"DROP TABLE IF EXISTS {_quote(table)}")
    for table, columns in COLUMNS.items():
        _drop_columns(conn, table, columns)
