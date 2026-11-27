from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from backend.app.api import auth, projects, review
from backend.app.core.database import engine
from backend.app.core.guard import Guard

app = FastAPI(
    title="SentinelAI",
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
app.add_middleware(Guard)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(review.router)


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    return JSONResponse(
        {
            "detail": "Input failed validation",
            "fields": [str(e["loc"][-1]) for e in exc.errors()],
        },
        status_code=422,
    )


@app.get("/api/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT id FROM users LIMIT 0"))
    return {"status": "ok", "mode": "bundled-samples"}
