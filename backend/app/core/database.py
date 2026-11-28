import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

url = os.environ.get("DATABASE_URL", "sqlite:///sentinel.sqlite")
if url.startswith(("postgres://", "postgresql://")):
    url = "postgresql+psycopg://" + url.split("://", 1)[1]
engine = create_engine(
    url,
    pool_pre_ping=True,
    **({"pool_size": 3, "max_overflow": 1} if url.startswith("postgresql") else {}),
    connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
)
if url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")


class Base(DeclarativeBase):
    pass


Session = sessionmaker(engine, expire_on_commit=False)


def database():
    with Session.begin() as session:
        yield session
