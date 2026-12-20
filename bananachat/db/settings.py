"""Site-wide settings (the single ``site_settings`` row) and shared runtime state."""

from __future__ import annotations

import json
import re
import time

from bananachat import db

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

DARK_PALETTE = {"primary": "#e6be32", "secondary": "#1d1d1d", "accent": "#cda624",
                "text": "#ededed", "sidebar": "#181818", "bg": "#141414"}
LIGHT_PALETTE = {"primary": "#8a6500", "secondary": "#ffffff", "accent": "#6f5000",
                 "text": "#202124", "sidebar": "#f4f1e8", "bg": "#faf9f5"}
PALETTE_KEYS = tuple(DARK_PALETTE)

# Every writable column of site_settings. Values are validated by callers.
COLUMNS = frozenset({
    "site_name", "signup_mode", "maintenance_mode", "maintenance_message", "setup_done",
    "default_theme_mode",
    *(f"{key}_color" for key in PALETTE_KEYS), *(f"light_{key}_color" for key in PALETTE_KEYS),
    "warning_banner_enabled", "warning_banner_dismissible", "warning_banner_message",
    "worker_offline_warning_enabled",
    "quota_auto_approve_enabled", "quota_auto_approve_max_tokens", "quota_auto_approve_max_weekly_tokens",
    "limits_usage_reset_at", "limits_weekly_reset_at",
    "effort_gating_enabled", "effort_default_level", "effort_auto_unlock", "effort_auto_active_days",
    "effort_auto_tokens", "effort_auto_period_days", "effort_auto_clean_days", "effort_auto_ceiling",
    "quota_fallback_to_local", "quota_fallback_to_cloud",
    "chat_local_token_consumption", "chat_cloud_token_consumption",
    "admin_two_step_required",
    "easter_mascot_shades", "easter_konami", "easter_egg_configs",
    "signin_mode", "hosting_allow_acting", "hosting_lookup_token",
})
# The second ("slow") token allowance, merged into the first by version 16 and dropped by version 36.
# Cached forms and older scripts may still send these: they are ignored, never an error.
RETIRED = frozenset({
    "default_slow_credits", "slow_credits_enabled", "chat_daily_slow_credits",
    "quota_auto_approve_max_slow_credits", "quota_auto_approve_max_slow_tokens",
})
# The easter eggs: the banana's sunglasses (enough clicks on it) and the key-sequence eggs
# (``easter_konami`` turns every egg of ``easter_egg_configs`` on or off, see bananachat.eggs).
EASTER_EGGS = ("mascot_shades", "konami")


def get() -> dict:
    """The settings row as a plain dict (an empty-but-valid dict if missing)."""
    row = db.one("SELECT * FROM site_settings WHERE id=1")
    if row is None:
        return {"site_name": "BananaChat", "setup_done": 0}
    return row.to_dict()


def update(**values) -> None:
    values = {name: value for name, value in values.items() if name not in RETIRED}
    unknown = set(values) - COLUMNS
    if unknown:
        raise ValueError(f"Unknown settings: {', '.join(sorted(unknown))}")
    if not values:
        return
    assignments = ", ".join(f"{name}=?" for name in values)
    db.execute(f"UPDATE site_settings SET {assignments} WHERE id=1", tuple(values.values()))


def palette(settings: dict, mode: str) -> dict:
    """The theme colours for *mode*; anything that is not ``#rrggbb`` falls back to the default."""
    base = LIGHT_PALETTE if mode == "light" else DARK_PALETTE
    prefix = "light_" if mode == "light" else ""
    result = {}
    for key, default in base.items():
        value = settings.get(f"{prefix}{key}_color")
        result[key] = value.lower() if isinstance(value, str) and HEX_COLOR.match(value) else default
    return result


# ----- runtime state shared by all worker processes -------------------------

def state_get(key: str, default=None, *, max_age: float | None = None):
    row = db.one("SELECT value, updated_at FROM runtime_state WHERE key=?", (key,))
    if row is None or (max_age is not None and time.time() - row["updated_at"] > max_age):
        return default
    try:
        return json.loads(row["value"])
    except ValueError:
        return default


def state_set(key: str, value) -> None:
    db.execute(
        "INSERT INTO runtime_state (key, value, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        (key, json.dumps(value, separators=(",", ":")), time.time()),
    )


def state_delete(key: str) -> None:
    db.execute("DELETE FROM runtime_state WHERE key=?", (key,))
