"""PostgreSQL durable queue for the optional local fixed-sample worker."""

import logging
import time

from fastapi import HTTPException
from sqlalchemy import select

from backend.app.api.review import SampleSelection, create
from backend.app.core.database import Session, engine
from backend.app.models.entities import Project, ScanJob, User


def process_one():
    with Session.begin() as db:
        job = db.scalar(
            select(ScanJob)
            .where(ScanJob.state == "queued")
            .order_by(ScanJob.created)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not job:
            return False
        owner = db.get(User, db.get(Project, job.project_id).owner)
        try:
            with db.begin_nested():
                result = create(job.project_id, SampleSelection(sample_id=job.sample_id), owner, db)
            job.scan_id = result["id"]
            job.state = "completed"
        except (HTTPException, ValueError, OSError, RuntimeError):
            logging.getLogger("sentinel.worker").warning("Fixed-sample job failed")
            job.message = "Sample analysis failed or exceeded the project quota"
            job.state = "failed"
        return True


if __name__ == "__main__":
    if engine.dialect.name != "postgresql":
        raise SystemExit("The background worker requires PostgreSQL row locking")
    while True:
        if not process_one():
            time.sleep(0.5)
