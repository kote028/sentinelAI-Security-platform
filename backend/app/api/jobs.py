import asyncio
import json
import os
import time

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select

from backend.app.api.auth import DB, Actor, digest
from backend.app.api.projects import accessible
from backend.app.api.review import SampleSelection
from backend.app.core.database import Session
from backend.app.models.entities import LoginSession, Project, ScanJob, User

router = APIRouter(prefix="/api/projects/{pid}/jobs")


def status(db, pid, jid):
    job = db.scalar(select(ScanJob).where(ScanJob.id == jid, ScanJob.project_id == pid))
    if not job:
        raise HTTPException(404, "Job unavailable")
    return {"id": job.id, "state": job.state, "scan_id": job.scan_id, "message": job.message}


@router.post("", status_code=202)
def submit(pid: str, data: SampleSelection, user: Actor, db: DB):
    accessible(db, user, pid)
    if os.getenv("QUEUE_ENABLED") != "true":
        raise HTTPException(503, "Background worker disabled. Use the synchronous scans endpoint.")
    db.scalar(select(Project.id).where(Project.id == pid).with_for_update())
    count = db.scalar(select(func.count(ScanJob.id)).where(ScanJob.project_id == pid))
    if count >= 20:
        raise HTTPException(429, "Assessment queue quota reached")
    job = ScanJob(project_id=pid, sample_id=data.sample_id)
    db.add(job)
    db.flush()
    return status(db, pid, job.id)


@router.get("/{jid}")
def get_job(pid: str, jid: str, user: Actor, db: DB):
    accessible(db, user, pid)
    return status(db, pid, jid)


@router.get("/{jid}/events")
def events(pid: str, jid: str, request: Request, user: Actor, db: DB):
    accessible(db, user, pid)
    initial = status(db, pid, jid)
    auth_digest = digest(request.cookies.get("session", ""))
    db.close()

    async def stream():
        last = None
        data = initial
        for _ in range(30):
            if data != last:
                yield "data: " + json.dumps(data) + "\n\n"
                last = data
            if data["state"] in {"completed", "failed"}:
                return
            await asyncio.sleep(1)
            with Session() as reader:
                session = reader.get(LoginSession, auth_digest)
                if not session or session.expires <= time.time() or not reader.get(ScanJob, jid):
                    return
                try:
                    accessible(reader, reader.get(User, session.user_id), pid)
                except HTTPException:
                    return
                data = status(reader, pid, jid)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )
