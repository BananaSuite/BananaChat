"""Version 35: "Keep me signed in" and the suite's sign-out.

* ``auth_sessions.keep_signed_in``: the session was asked to stay ("Keep me signed in" on the sign-in form,
  or the same choice made on BananaWiki Hosting). Such a session lasts ``BC_REMEMBER_DAYS`` and its cookie
  outlives the browser; any other ends with the browser and after ``BC_SESSION_DAYS`` without use. Sessions
  from before the upgrade were all kept: they stay so.
* ``auth_sessions.via_hosting``: the session started with a BananaWiki Hosting sign-in.
* ``hosting_signout_state``: how far this site has read BananaWiki Hosting's sign-outs (``GET /oauth/signouts``):
  signing out of the portal, a wiki or another app ends this site's BananaWiki Hosting sessions of the same
  person (sessions started with a password here are this site's own business, as on the wikis and BananaGit).

Safe to run again. Frozen: do not import live defaults or validators.
"""

from sqlite_migrations import add_columns


def upgrade(conn):
    add_columns(conn, "auth_sessions", {"keep_signed_in": "INTEGER NOT NULL DEFAULT 1",
                                        "via_hosting": "INTEGER NOT NULL DEFAULT 0"})
    conn.execute("CREATE TABLE IF NOT EXISTS hosting_signout_state ("
                 "id INTEGER PRIMARY KEY CHECK (id = 1), "
                 "cursor INTEGER NOT NULL DEFAULT 0, "
                 "checked_at TEXT)")
