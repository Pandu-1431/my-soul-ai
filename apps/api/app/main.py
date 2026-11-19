from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session
from app.routers import chat, conversations, departments, memories, research, upsc

app = FastAPI(title="MY SOUL AI API", version="0.1.0")
for module in (departments, memories, conversations, chat, research, upsc):
    app.include_router(module.router)


@app.get("/api/health")
def health(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
