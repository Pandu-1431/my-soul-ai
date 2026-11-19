"""Set (or reset) a user's password from the terminal.

Usage (from apps/api):  .venv/bin/python -m app.auth.set_password you@example.com
Prompts twice without echoing. Creates the user if it doesn't exist and logs
out all of that user's existing sessions.
"""

import getpass
import sys

from sqlalchemy.engine import make_url

from app.auth.service import MIN_PASSWORD_LENGTH, set_password
from app.config import get_settings
from app.db import SessionLocal


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m app.auth.set_password EMAIL")
    email = sys.argv[1]
    target = make_url(get_settings().database_url)
    print(f"Setting the password for {email} in database '{target.database}' on {target.host}")
    print(f"Use at least {MIN_PASSWORD_LENGTH} characters.")
    password = getpass.getpass("New password: ")
    if getpass.getpass("Repeat password: ") != password:
        sys.exit("Passwords do not match; nothing changed.")
    try:
        with SessionLocal() as session:
            set_password(session, email, password)
    except ValueError as error:
        sys.exit(f"{error}; nothing changed.")
    print("Password set. You can now log in.")


if __name__ == "__main__":
    main()
