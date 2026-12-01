from collections.abc import Awaitable, Callable
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.deps import get_current_user
from app.depts import discover
from app.routers import (
    approvals,
    auth,
    chat,
    conversations,
    departments,
    memories,
    orchestrator,
    research,
    settings,
    upsc,
)

_dev = get_settings().env == "development"
# Interactive API docs only in development; production doesn't advertise its routes.
app = FastAPI(
    title="MY SOUL AI API",
    version="0.1.0",
    docs_url="/api/docs" if _dev else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if _dev else None,
)

# Every feature router requires login; only health and the auth routes are public.
app.include_router(auth.router)
for module in (
    departments,
    memories,
    conversations,
    chat,
    research,
    upsc,
    settings,
    approvals,
    orchestrator,
):
    app.include_router(module.router, dependencies=[Depends(get_current_user)])
# Specialist department workspaces (app/depts/<id>/router.py), discovered automatically.
for _department_id, department_router in discover():
    app.include_router(department_router, dependencies=[Depends(get_current_user)])

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


@app.middleware("http")
async def reject_cross_site_writes(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Block writes from other websites (CSRF), on top of SameSite=Lax cookies."""
    origin = request.headers.get("origin")
    if request.method in UNSAFE_METHODS and origin:
        same_host = urlsplit(origin).netloc == request.headers.get("host")
        if not same_host and origin not in get_settings().allowed_origins:
            return JSONResponse({"detail": "Cross-site request blocked"}, status_code=403)
    return await call_next(request)


@app.middleware("http")
async def api_response_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Personal data must not be cached or sniffed by browsers or intermediaries."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.get("/api/health")
def health(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
