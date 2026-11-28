"""Write an assessment of the bundled telemetry fixture to the reports directory."""

import os
import tempfile
from pathlib import Path
from alembic import command
from alembic.config import Config


def main():
    with tempfile.TemporaryDirectory() as directory:
        os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(directory) / "example.sqlite")
        from backend.app.api.auth import guest
        from backend.app.api.review import create, SampleSelection
        from backend.app.api.projects import projects
        from backend.app.services.reports import export
        from backend.app.core.database import Session
        from backend.app.models.entities import User
        from fastapi import Response

        command.upgrade(Config("alembic.ini"), "head")
        with Session.begin() as db:
            user = db.get(User, guest(db, Response())["id"])
            project = projects(user, db)[0]
            result = create(project["id"], SampleSelection(sample_id="telemetry"), user, db)
            for fmt in ("json", "pdf", "sarif", "csv"):
                Path(f"reports/telemetry.{fmt}").write_bytes(export(result, fmt).body)


if __name__ == "__main__":
    main()
