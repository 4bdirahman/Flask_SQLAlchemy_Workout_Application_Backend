"""Application configuration."""

import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
_database_file = os.path.join(INSTANCE_DIR, "app.db").replace("\\", "/")


def sqlite_path(uri):
    """Return the filesystem path for a sqlite URI, or None for memory databases."""
    prefix = "sqlite:///"
    if not isinstance(uri, str) or not uri.startswith(prefix):
        return None
    path = uri[len(prefix) :]
    if not path or path == ":memory:" or path.startswith(":"):
        return None
    return path


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{_database_file}"
    )
