"""The BananaChat database: a new installation starts from ``schema.sql``, an existing one runs what it lacks.

``PRAGMA user_version`` holds the schema version. A new database is created
from ``schema.sql`` (version :data:`SCHEMA_FILE_VERSION`) followed by any later
migration, so new and upgraded installations end up with the same schema.
Append new migrations at the end of :data:`MIGRATIONS`; never edit a released one.

=====  =====================================================================
29     BananaChat 1.8.0, the oldest schema this release upgrades. Older
       installations upgrade to 1.8.0 first.
30     Sign in with E-PEEL (``hosting_links``).
31     Easter eggs the administrator designs.
32     Fewer appearance choices.
33     Sign-in methods, confirmations and acting administrators with E-PEEL.
34     The announcement shows whenever it has a text.
35     "Keep me signed in" and the suite's sign-out.
36     Unused features, settings and columns removed (:mod:`.v36_cleanup`).
=====  =====================================================================

Each module's docstring has the details.
"""

from pathlib import Path

from sqlite_migrations import execute_script

from .v30_hosting_signin import upgrade as v30_hosting_signin
from .v31_easter_eggs import upgrade as v31_easter_eggs
from .v32_simpler_appearance import upgrade as v32_simpler_appearance
from .v33_hosting_signin_round3 import upgrade as v33_hosting_signin_round3
from .v34_announcement_text import upgrade as v34_announcement_text
from .v35_keep_signed_in import upgrade as v35_keep_signed_in
from .v36_cleanup import upgrade as v36_cleanup

# The on-disk identity of BananaChat databases: ASCII "BAIA", from when the project was named BananaAI.
# Every existing database carries it, so it never changes.
APPLICATION_ID = 0x42414941

BASELINE = 29
MIGRATIONS = (
    v30_hosting_signin,  # 29 -> 30
    v31_easter_eggs,
    v32_simpler_appearance,
    v33_hosting_signin_round3,
    v34_announcement_text,
    v35_keep_signed_in,
    v36_cleanup,  # 35 -> 36
)
SCHEMA_VERSION = BASELINE + len(MIGRATIONS)
SCHEMA_FILE_VERSION = 36  # the version schema.sql describes


def bootstrap(conn) -> None:
    """Create a brand-new database at :data:`SCHEMA_VERSION`."""
    execute_script(conn, Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
    for migration in MIGRATIONS[SCHEMA_FILE_VERSION - BASELINE:]:
        migration(conn)
