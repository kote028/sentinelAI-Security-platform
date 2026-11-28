import time
import uuid

from sqlalchemy import JSON, Double, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column as col

from backend.app.core.database import Base


def key():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    username: Mapped[str] = col(String(80), unique=True)
    password_hash: Mapped[str | None] = col(Text)
    role: Mapped[str] = col(String(16))
    created: Mapped[float] = col(Double, default=time.time)


class LoginSession(Base):
    __tablename__ = "sessions"
    digest: Mapped[str] = col(String(64), primary_key=True)
    refresh_digest: Mapped[str | None] = col(String(64), unique=True)
    user_id: Mapped[str] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    expires: Mapped[float] = col(Double)
    refresh_expires: Mapped[float] = col(Double)


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    owner: Mapped[str] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = col(String(100))
    created: Mapped[float] = col(Double, default=time.time)


class Scan(Base):
    __tablename__ = "scans"
    __table_args__ = (UniqueConstraint("project_id", "slot"),)
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    project_id: Mapped[str] = col(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    slot: Mapped[int] = col(Integer)
    sample_id: Mapped[str] = col(String(100))
    created: Mapped[float] = col(Double, default=time.time)
    duration_ms: Mapped[float] = col(Float)
    metadata_json: Mapped[dict] = col(JSON)


class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    scan_id: Mapped[str] = col(ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = col(String(20), default="open")
    evidence_json: Mapped[dict] = col(JSON)


class Audit(Base):
    __tablename__ = "audit_logs"
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    user_id: Mapped[str] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = col(String(64))
    subject: Mapped[str | None] = col(String(100))
    created: Mapped[float] = col(Double, default=time.time)


class ScanJob(Base):
    __tablename__ = "scan_jobs"
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    project_id: Mapped[str] = col(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    sample_id: Mapped[str] = col(String(100))
    state: Mapped[str] = col(String(20), default="queued", index=True)
    scan_id: Mapped[str | None] = col(ForeignKey("scans.id", ondelete="CASCADE"))
    created: Mapped[float] = col(default=time.time)
    message: Mapped[str | None] = col(String(120))


class ProjectMember(Base):
    __tablename__ = "project_members"
    project_id: Mapped[str] = col(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = col(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class FindingAssignment(Base):
    __tablename__ = "finding_assignments"
    finding_id: Mapped[str] = col(ForeignKey("findings.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[str] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class AssistantTurn(Base):
    __tablename__ = "assistant_turns"
    id: Mapped[str] = col(String(36), primary_key=True, default=key)
    user_id: Mapped[str] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = col(String(1000))
    answer: Mapped[dict] = col(JSON)
    created: Mapped[float] = col(Float, default=time.time)
