from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from backend.app.api.auth import DB, Actor, Strict, audit
from backend.app.models.entities import (
    Finding,
    FindingAssignment,
    Project,
    ProjectMember,
    Scan,
    User,
)

router = APIRouter(prefix="/api/projects")


class Name(Strict):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


def membership(user):
    grants = select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
    return (Project.owner == user.id) | Project.id.in_(grants)


def accessible(db, user, pid):
    project = db.scalar(select(Project).where(membership(user), Project.id == pid))
    if not project:
        raise HTTPException(404, "Project unavailable")
    return project


def owned(db, user, pid):
    project = db.scalar(select(Project).where(Project.owner == user.id, Project.id == pid))
    if not project:
        raise HTTPException(404, "Project unavailable")
    return project


def summary(project, user):
    return {"id": project.id, "name": project.name, "can_manage": project.owner == user.id}


@router.get("")
def projects(user: Actor, db: DB):
    return [
        summary(p, user)
        for p in db.scalars(select(Project).where(membership(user)).order_by(Project.created))
    ]


@router.post("", status_code=201)
def create(data: Name, user: Actor, db: DB):
    if db.scalar(select(func.count(Project.id)).where(Project.owner == user.id)) >= (
        4 if user.role == "guest" else 32
    ):
        raise HTTPException(429, "Project quota reached")
    p = Project(name=data.name.strip(), owner=user.id)
    db.add(p)
    db.flush()
    audit(db, user, "project.created", p.id)
    return summary(p, user)


@router.delete("/{pid}", status_code=204)
def remove(pid: str, user: Actor, db: DB):
    db.delete(owned(db, user, pid))
    audit(db, user, "project.deleted", pid)
    return Response(status_code=204)


class Collaborator(Strict):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,48}$")


@router.post("/{pid}/members", status_code=201)
def add_member(pid: str, data: Collaborator, user: Actor, db: DB):
    project = owned(db, user, pid)
    if user.role != "member":
        raise HTTPException(403, "Guests cannot share projects")
    target = db.scalar(
        select(User).where(User.username == data.username.lower(), User.role == "member")
    )
    if not target:
        raise HTTPException(404, "Registered reviewer unavailable")
    if target.id == project.owner or db.get(ProjectMember, (pid, target.id)):
        raise HTTPException(409, "Already has access")
    db.add(ProjectMember(project_id=pid, user_id=target.id))
    audit(db, user, "project.reviewer.added", pid)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Membership changed concurrently") from None
    return {"id": target.id, "username": target.username}


@router.delete("/{pid}/members/{uid}", status_code=204)
def revoke_member(pid: str, uid: str, user: Actor, db: DB):
    owned(db, user, pid)
    grant = db.get(ProjectMember, (pid, uid))
    if not grant:
        raise HTTPException(404, "Membership unavailable")
    db.delete(grant)
    owned_findings = select(Finding.id).join(Scan).where(Scan.project_id == pid)
    db.execute(
        delete(FindingAssignment).where(
            FindingAssignment.user_id == uid, FindingAssignment.finding_id.in_(owned_findings)
        )
    )
    audit(db, user, "project.reviewer.revoked", pid)
    return Response(status_code=204)


@router.get("/{pid}/members")
def members(pid: str, user: Actor, db: DB):
    project = accessible(db, user, pid)
    collaborator_ids = select(ProjectMember.user_id).where(ProjectMember.project_id == pid)
    reviewers = db.scalars(
        select(User)
        .where((User.id == project.owner) | User.id.in_(collaborator_ids))
        .order_by(User.username)
    )
    return [{"id": r.id, "username": r.username, "owner": r.id == project.owner} for r in reviewers]
