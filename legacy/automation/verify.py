
import ast
import sqlite3
from pathlib import Path

root = Path(__file__).resolve().parent.parent

source = (root / "main.py").read_text()
ast.parse(source)

assert "MY_SOUL_AI_CENTRAL_BRAIN_V4_CHAT_V1" in source

db = root / "database/mysoul.db"
uri = db.resolve().as_uri() + "?mode=ro"

with sqlite3.connect(uri, uri=True) as con:
    assert con.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0] == "ok"

print("PASS - Central Brain v4 source")
print("PASS - Python syntax")
print("PASS - Database integrity")
print("PASS - Read-only verification")
