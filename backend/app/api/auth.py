import hashlib
import os
import secrets
import time
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.database import database
from backend.app.models.entities import Audit, LoginSession, Project, User

router = APIRouter()
DB = Annotated[Session, Depends(database, scope="function")]
hasher = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=1)
dummy = hasher.hash(secrets.token_urlsafe(32))


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Strict):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,48}$")
    password: SecretStr = Field(min_length=12, max_length=128)


def audit(db, user, action, subject=None):
    db.add(Audit(user_id=user.id, action=action, subject=subject))


def profile(user):
    return {"id": user.id, "username": user.username, "role": user.role}


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, user, response):
    now = time.time()
    guest = user.role == "guest"
    ttl = 3600 if guest else 900
    token, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    db.add(
        LoginSession(
            digest=digest(token),
            refresh_digest=None if guest else digest(refresh),
            user_id=user.id,
            expires=now + ttl,
            refresh_expires=now + (ttl if guest else 604800),
        )
    )
    opts = dict(
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "true").lower() == "true",
        samesite="strict",
    )
    response.set_cookie("session", token, max_age=ttl, path="/api", **opts)
    if not guest:
        response.set_cookie("refresh", refresh, max_age=604800, path="/api", **opts)
    return profile(user)


def current(request: Request, db: DB):
    session = db.get(LoginSession, digest(request.cookies.get("session", "")))
    if not session or session.expires <= time.time():
        raise HTTPException(401, "Session expired or missing")
    return db.get(User, session.user_id)


Actor = Annotated[User, Depends(current)]


@router.post("/guest", status_code=201)
def guest(db: DB, response: Response):
    db.execute(delete(User).where(User.role == "guest", User.created < time.time() - 3600))
    db.execute(delete(LoginSession).where(LoginSession.refresh_expires < time.time()))
    user = User(username="guest-" + secrets.token_hex(12), role="guest")
    db.add(user)
    db.flush()
    db.add(Project(owner=user.id, name="Firmware workbench"))
    audit(db, user, "session.guest")
    return issue(db, user, response)


@router.post("/register", status_code=201)
def register(data: Credentials, db: DB, response: Response):
    if data.username.lower().startswith("guest-"):
        raise HTTPException(422, "Reserved username")
    user = User(
        username=data.username.lower(),
        password_hash=hasher.hash(data.password.get_secret_value()),
        role="member",
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Username unavailable") from None
    audit(db, user, "account.created")
    return issue(db, user, response)


@router.post("/login")
def login(data: Credentials, db: DB, response: Response):
    user = db.scalar(select(User).where(User.username == data.username.lower()))
    try:
        hasher.verify(
            user.password_hash if user and user.password_hash else dummy,
            data.password.get_secret_value(),
        )
    except VerifyMismatchError:
        raise HTTPException(401, "Invalid credentials") from None
    if not user or not user.password_hash:
        raise HTTPException(401, "Invalid credentials")
    audit(db, user, "session.login")
    return issue(db, user, response)


@router.post("/refresh")
def refresh(request: Request, response: Response, db: DB):
    hashed = digest(request.cookies.get("refresh", ""))
    old = db.execute(
        delete(LoginSession)
        .where(
            LoginSession.refresh_digest == hashed,
            LoginSession.refresh_expires > time.time(),
        )
        .returning(LoginSession.user_id)
    ).scalar_one_or_none()
    if not old:
        raise HTTPException(401, "Refresh session invalid")
    return issue(db, db.get(User, old), response)


@router.post("/logout")
def logout(request: Request, response: Response, db: DB):
    db.execute(
        delete(LoginSession).where(
            (LoginSession.digest == digest(request.cookies.get("session", "")))
            | (LoginSession.refresh_digest == digest(request.cookies.get("refresh", "")))
        )
    )
    response.delete_cookie("session", path="/api")
    response.delete_cookie("refresh", path="/api")
    return {"signed_out": True}


@router.get("/me")
def me(user: Actor):
    return profile(user)


class ProfileUpdate(Strict):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,48}$")


@router.patch("/me")
def edit_profile(data: ProfileUpdate, user: Actor, db: DB):
    if user.role != "member":
        raise HTTPException(403, "A registered account is required")
    if data.username.lower().startswith("guest-"):
        raise HTTPException(422, "Reserved username")
    user.username = data.username.lower()
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Username unavailable") from None
    audit(db, user, "profile.updated")
    return profile(user)
