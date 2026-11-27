import os
import tempfile
from pathlib import Path
from alembic import command
from alembic.config import Config
import pytest
from fastapi.testclient import TestClient

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(temp.name) / "test.sqlite")
os.environ["COOKIE_SECURE"] = "true"
from backend.app.main import app  # noqa: E402

command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture
def client():
    app.middleware_stack = None
    with TestClient(app, base_url="https://testserver") as client:
        yield client
