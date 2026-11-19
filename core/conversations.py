from core.database import get_connection

ALLOWED_ROLES = {"user", "assistant", "system"}


def create_conversation(title="New conversation"):
    title = str(title).strip() or "New conversation"

    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO conversations (title) VALUES (?)",
            (title,)
        )

        conversation_id = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

    return dict(row)


def add_message(conversation_id, role, content, department_id=None):
    role = str(role).strip().lower()
    content = str(content).strip()

    if role not in ALLOWED_ROLES:
        raise ValueError("Invalid message role")

    if not content:
        raise ValueError("Message content cannot be empty")

    with get_connection() as conn:
        conversation = conn.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        if conversation is None:
            raise ValueError("Conversation not found")

        cursor = conn.execute("""
            INSERT INTO messages (
                conversation_id, role, content, department_id
            )
            VALUES (?, ?, ?, ?)
        """, (conversation_id, role, content, department_id))

        message_id = cursor.lastrowid

        conn.execute("""
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (conversation_id,))

        row = conn.execute(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,)
        ).fetchone()

    return dict(row)


def list_conversations(limit=50):
    limit = max(1, min(int(limit), 100))

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM conversations
            ORDER BY updated_at DESC, id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]


def get_messages(conversation_id, limit=100):
    limit = max(1, min(int(limit), 500))

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM (
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
        """, (conversation_id, limit)).fetchall()

    return [dict(row) for row in rows]
