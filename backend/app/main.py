from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text

from backend.app.api import auth, jobs, projects, review
from backend.app.core.database import engine
from backend.app.core.guard import Guard, responses

app = FastAPI(
    title="SentinelAI",
    version="0.1.0",
    docs_url="/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)
app.add_middleware(Guard)
for router in (auth.router, projects.router, review.router, jobs.router):
    app.include_router(router, prefix="/api/v1")
    app.include_router(router, prefix="/api", include_in_schema=False)


@app.get("/api/docs", include_in_schema=False)
def proxied_docs():
    return get_swagger_ui_html(openapi_url=app.openapi_url, title="SentinelAI API")


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    return JSONResponse(
        {
            "detail": "Input failed validation",
            "fields": [str(e["loc"][-1]) for e in exc.errors()],
        },
        status_code=422,
    )


@app.get("/api/health", include_in_schema=False)
@app.get("/api/v1/health")
@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT id FROM users LIMIT 0"))
    return {"status": "ok", "mode": "bundled-samples"}


@app.get("/api/metrics", response_class=PlainTextResponse)
def metrics():
    lines = ["# TYPE sentinel_http_responses_total counter"]
    lines.extend(
        f'sentinel_http_responses_total{{status="{status}"}} {count}'
        for status, count in sorted(responses.items())
    )
    return "\n".join(lines) + "\n"
