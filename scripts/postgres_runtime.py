"""Fail-closed entry point for the explicit PostgreSQL image profile."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from securecloud.access import AccessSettings
from securecloud.app import create_app as application_factory


def create_app():
    # This is the container contract, not a change to the default SQLite fixture.
    if os.environ.get("SECURECLOUD_AUTH_MODE") != "bearer":
        raise ValueError("PostgreSQL image requires bearer authentication")
    if not os.environ.get("SECURECLOUD_WORKSPACE_ID"):
        raise ValueError("PostgreSQL image requires an explicit workspace binding")
    if os.environ.get("SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS") != "true":
        raise ValueError("PostgreSQL image requires explicit database connection opt-in")
    if os.environ.get("SECURECLOUD_DATABASE_URL"):
        raise ValueError("PostgreSQL image requires a mounted database URL file")
    path = os.environ.get("SECURECLOUD_DATABASE_URL_FILE")
    if not path:
        raise ValueError("PostgreSQL image requires a mounted database URL file")
    try:
        with Path(path).open(encoding="utf-8") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError()
        url = raw.strip()
        if not url or urlsplit(url).scheme not in {"postgres", "postgresql"}:
            raise ValueError()
    except (OSError, UnicodeError, ValueError):
        raise ValueError("PostgreSQL database URL file is unavailable or invalid") from None
    access = AccessSettings.from_environment()
    return application_factory(access_settings=access, database_url=url, allow_external_connections=True)
