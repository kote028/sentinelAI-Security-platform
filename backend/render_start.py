"""Migrate through the direct database endpoint and serve with the runtime pool."""

import os
import subprocess
import sys
from urllib.parse import urlsplit


def main():
    direct = os.environ.pop("MIGRATION_DATABASE_URL")
    runtime = os.environ["DATABASE_URL"]
    origin = urlsplit(os.environ["PUBLIC_ORIGIN"])
    if (
        origin.scheme != "https"
        or not origin.hostname
        or origin.path
        or origin.username
        or origin.query
        or origin.fragment
    ):
        raise SystemExit("PUBLIC_ORIGIN must be the exact HTTPS frontend origin")
    for dsn in (direct, runtime):
        if urlsplit(dsn).scheme not in {"postgres", "postgresql", "postgresql+psycopg"}:
            raise SystemExit("Render requires PostgreSQL")
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env={**os.environ, "DATABASE_URL": direct},
        check=True,
    )
    # Render's reverse proxy can send consecutive requests via different peers.
    os.environ["SENTINEL_SHARED_IDENTITY_QUOTA"] = "true"
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            os.getenv("PORT", "8000"),
            "--limit-concurrency",
            "24",
            "--no-access-log",
        ],
    )


if __name__ == "__main__":
    main()
