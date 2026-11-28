import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from backend.app.api.auth import DB, Actor, Strict, audit
from backend.app.api.projects import owned
from backend.app.models.entities import Finding, Scan
from backend.app.services.reports import export
from ml.inference import predict
from security import lab
from security.vulnerability_intelligence.risk import compare_scans, risk_score

router = APIRouter(prefix="/api")
ROOT = Path(__file__).resolve().parents[3]


class SampleSelection(Strict):
    sample_id: Literal["telemetry", "telemetry-checked"]


class Status(Strict):
    status: Literal["open", "reviewing", "resolved"]


class Question(Strict):
    question: str = Field(min_length=1, max_length=1000, pattern=r"\S")


def detail(db, s):
    fs = db.scalars(select(Finding).where(Finding.scan_id == s.id).order_by(Finding.id))
    return {
        "id": s.id,
        "sample_id": s.sample_id,
        "created_at": datetime.fromtimestamp(s.created, timezone.utc).isoformat(),
        "duration_ms": s.duration_ms,
        **s.metadata_json,
        "findings": [{**f.evidence_json, "id": f.id, "status": f.status} for f in fs],
    }


def stored(db, user, pid, sid):
    owned(db, user, pid)
    s = db.scalar(select(Scan).where(Scan.id == sid, Scan.project_id == pid))
    if s is None:
        raise HTTPException(404, "Scan unavailable")
    return detail(db, s)


@router.get("/samples")
def samples(user: Actor):
    return lab.samples()


@router.post("/projects/{pid}/scans", status_code=201)
def create(pid: str, data: SampleSelection, user: Actor, db: DB):
    owned(db, user, pid)
    slot = (db.scalar(select(func.max(Scan.slot)).where(Scan.project_id == pid)) or 0) + 1
    if slot > (20 if user.role == "guest" else 100):
        raise HTTPException(429, "Scan quota reached")
    start = time.perf_counter()
    evidence = lab.scan(data.sample_id)
    prediction = predict(evidence["source"])
    s = Scan(
        project_id=pid,
        sample_id=data.sample_id,
        slot=slot,
        duration_ms=round((time.perf_counter() - start) * 1000, 3),
        metadata_json={k: evidence[k] for k in ("filename", "sha256", "tools")}
        | {"prediction": prediction},
    )
    db.add(s)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Concurrent scan completed. Retry.") from None
    for row in evidence["findings"]:
        db.add(
            Finding(
                scan_id=s.id,
                evidence_json={
                    **row,
                    "rule": row["title"],
                    "verification": "suspected",
                },
            )
        )
    audit(db, user, "scan.completed", s.id)
    db.flush()
    return detail(db, s)


@router.get("/projects/{pid}/scans")
def history(pid: str, user: Actor, db: DB):
    owned(db, user, pid)
    return [
        detail(db, s)
        for s in db.scalars(
            select(Scan).where(Scan.project_id == pid).order_by(Scan.created.desc())
        )
    ]


@router.get("/projects/{pid}/scans/{sid}")
def scan_detail(pid: str, sid: str, user: Actor, db: DB):
    return stored(db, user, pid, sid)


@router.patch("/projects/{pid}/findings/{fid}")
def update(pid: str, fid: str, data: Status, user: Actor, db: DB):
    owned(db, user, pid)
    f = db.scalar(select(Finding).join(Scan).where(Scan.project_id == pid, Finding.id == fid))
    if not f:
        raise HTTPException(404, "Finding unavailable")
    f.status = data.status
    audit(db, user, "finding." + data.status, f.id)
    return {**f.evidence_json, "id": fid, "status": f.status}


@router.get("/projects/{pid}/scans/{sid}/report/{fmt}")
def report(pid: str, sid: str, fmt: Literal["json", "sarif", "pdf", "csv"], user: Actor, db: DB):
    return export(stored(db, user, pid, sid), fmt)


@router.get("/projects/{pid}/lab/{name}")
def laboratory(pid: str, name: Literal["boot", "sbom", "parser", "binary"], user: Actor, db: DB):
    owned(db, user, pid)
    return {
        "boot": lab.boot,
        "sbom": lab.sbom,
        "binary": lab.inspect_binary,
        "parser": lab.regressions,
    }[name]()


@router.get("/model")
def model(user: Actor):
    directory = ROOT / "ml/evaluation"
    report = json.loads((directory / "results.json").read_text())
    encoder = json.loads((directory / "codebert.json").read_text())
    report["models"]["codebert"] = encoder["test"]
    report["external_juliet"] = json.loads((directory / "juliet.json").read_text())
    report["external_codebert"] = encoder["transfer"]
    report["encoder_training"] = encoder["history"]
    return report


@router.post("/inference")
def inference(data: SampleSelection, user: Actor):
    return predict(next(s["source"] for s in lab.samples() if s["id"] == data.sample_id))


@router.get("/intel/{cve}")
def intelligence(cve: str, user: Actor):
    try:
        record = lab.intelligence(cve)
        return {
            **record,
            "triage": risk_score(
                cvss=record.get("cvss"), epss=record.get("epss"), kev=record.get("kev")
            ),
        }
    except ValueError:
        raise HTTPException(422, "Use an exact CVE identifier") from None


@router.post("/assistant")
def assistant(data: Question, user: Actor):
    return lab.assist(data.question)


@router.get("/projects/{pid}/comparison")
def comparison(pid: str, before: str, after: str, user: Actor, db: DB):
    return compare_scans(stored(db, user, pid, before), stored(db, user, pid, after))


class RiskContext(Strict):
    criticality: float = Field(ge=0, le=1)
    exposure: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)


@router.post("/intel/{cve}/priority")
def prioritize(cve: str, context: RiskContext, user: Actor):
    record = intelligence(cve, user)
    return {
        "id": record["id"],
        "source_cvss": record.get("cvss"),
        "sources": record["sources"],
        "priority": risk_score(
            cvss=record.get("cvss"),
            epss=record.get("epss"),
            kev=record.get("kev"),
            **context.model_dump(),
        ),
    }
