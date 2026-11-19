"""
MY SOUL AI - Conversation Memory v1.

Local, read-only conversation search.
No external AI calls or database writes.
"""

import sqlite3
from pathlib import Path


def search_conversation_memory(query, limit=5):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    query = query.strip()

    if isinstance(limit, bool):
        raise ValueError("Invalid result limit")

    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ValueError("Invalid result limit")

    if not 1 <= limit <= 20:
        raise ValueError("Result limit must be 1-20")

    db = (
        Path(__file__).resolve().parent.parent
        / "database"
        / "mysoul.db"
    )

    if not db.is_file():
        raise FileNotFoundError("Memory database missing")

    uri = db.resolve().as_uri() + "?mode=ro"

    with sqlite3.connect(uri, uri=True) as con:
        con.row_factory = sqlite3.Row

        columns = {
            row["name"]
            for row in con.execute(
                "PRAGMA table_info(messages)"
            )
        }

        required = {
            "id", "conversation_id", "role", "content"
        }

        if not required.issubset(columns):
            raise RuntimeError(
                "Unsupported messages table structure"
            )

        # Escape LIKE wildcards so the query is literal.
        pattern = (
            "%"
            + query.replace("\\", "\\\\")
                   .replace("%", "\\%")
                   .replace("_", "\\_")
            + "%"
        )

        rows = con.execute(
            """
            SELECT id, conversation_id, role, content
            FROM messages
            WHERE role IN ('user', 'assistant')
              AND content LIKE ? ESCAPE '\\'
            ORDER BY id DESC
            LIMIT ?
            """,
            (pattern, limit)
        ).fetchall()

    results = [
        {
            "id": row["id"],
            "conversation_id": row["conversation_id"],
            "role": row["role"],
            "preview": (row["content"] or "")[:500],
            "source": "conversation_history"
        }
        for row in rows
    ]

    return {
        "query": query,
        "count": len(results),
        "results": results,
        "retrieval": "local_keyword_search",
        "read_only": True
    }
