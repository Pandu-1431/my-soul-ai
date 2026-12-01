"""Run today's daily brief from the terminal or a scheduler.

Usage (from apps/api):  .venv/bin/python -m app.orchestrator.scheduled you@example.com

Safe to run repeatedly: today's brief is created once and executed once. It only generates
text; nothing here contacts an external service except the configured AI provider.
"""

import sys
from datetime import date

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import User
from app.orchestrator import brief, runner


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m app.orchestrator.scheduled EMAIL")
    email = sys.argv[1].strip().lower()
    with SessionLocal() as session:
        user = session.scalar(select(User).where(func.lower(User.email) == email))
        if user is None:
            sys.exit(f"No user {email}")
        run = brief.get_or_create(session, user, date.today())
        if run.status == "planned":
            run = runner.execute(session, user, run.id)
        print(f"Brief run #{run.id}: {run.status}")


if __name__ == "__main__":
    main()
