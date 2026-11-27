from fastapi import APIRouter, HTTPException, Response
from pydantic import Field
from sqlalchemy import select, func
from backend.app.api.auth import Actor, DB, Strict, audit
from backend.app.models.entities import Project

router = APIRouter(prefix="/api/projects")


class Name(Strict):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


def owned(db, user, pid):
    project = db.scalar(
        select(Project).where(Project.owner == user.id, Project.id == pid)
    )
    if not project:
        raise HTTPException(404, "Project unavailable")
    return project


def summary(project):
    return {"id": project.id, "name": project.name}


@router.get("")
def projects(user: Actor, db: DB):
    return [
        summary(p)
        for p in db.scalars(
            select(Project).where(Project.owner == user.id).order_by(Project.created)
        )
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
    return summary(p)


@router.delete("/{pid}", status_code=204)
def remove(pid: str, user: Actor, db: DB):
    db.delete(owned(db, user, pid))
    audit(db, user, "project.deleted", pid)
    return Response(status_code=204)
