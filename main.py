from core.upsc_api import practice_api, topic_api, revision_api, complete_revision_api
import os
import asyncio
import sqlite3
from pathlib import Path
from contextlib import contextmanager

from starlette.applications import Starlette
from starlette.responses import JSONResponse, FileResponse
from starlette.routing import Route

from departments.registry import get_all_departments
from core.brain import prepare_request
from core.ai_gateway import generate, GatewayError
from core.context_v2 import build_context
from core.conversations import get_messages
# MY_SOUL_AI_CONTEXT_V2_INTEGRATION
# MY_SOUL_AI_GATEWAY_V1_INTEGRATION
from core.conversations import (
    create_conversation,
    add_message,
    list_conversations,
    get_messages
)

DB_PATH = Path(__file__).parent / "database" / "mysoul.db"
HTML_PATH = Path(__file__).parent / "dashboard.html"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


async def home(request):
    return FileResponse(HTML_PATH)


async def health(request):
    return JSONResponse({
        "status": "healthy",
        "server": "MY SOUL AI"
    })


# EXISTING NOTES API

async def create_note(request):
    try:
        data = await request.json()
        title = str(data.get("title", "")).strip()
        content = str(data.get("content", ""))

        if not title:
            return JSONResponse(
                {"error": "Title required"},
                status_code=400
            )

        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO notes (title, content) VALUES (?, ?)",
                (title, content)
            )
            note_id = cursor.lastrowid

        return JSONResponse({
            "message": "Note saved",
            "id": note_id,
            "title": title
        }, status_code=201)

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)


async def get_notes(request):
    q = request.query_params.get("q", "").strip()

    with get_db() as conn:
        rows = conn.execute("""
            SELECT * FROM notes
            WHERE title LIKE ? OR content LIKE ?
            ORDER BY id DESC
        """, (f"%{q}%", f"%{q}%")).fetchall()

    return JSONResponse({
        "notes": [dict(row) for row in rows]
    })


async def get_note(request):
    note_id = request.path_params["note_id"]

    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM notes WHERE id = ?",
            (note_id,)
        ).fetchone()

    if row is None:
        return JSONResponse(
            {"error": "Note not found"},
            status_code=404
        )

    return JSONResponse(dict(row))


async def delete_note(request):
    note_id = request.path_params["note_id"]

    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM notes WHERE id = ?",
            (note_id,)
        )

    if cursor.rowcount == 0:
        return JSONResponse(
            {"error": "Note not found"},
            status_code=404
        )

    return JSONResponse({
        "message": "Note deleted",
        "id": note_id
    })


# STRUCTURED MEMORY API

async def create_memory(request):
    try:
        data = await request.json()

        if not isinstance(data, dict):
            return JSONResponse(
                {"error": "JSON object required"},
                status_code=400
            )

        title = str(data.get("title", "")).strip()
        content = str(data.get("content", ""))
        category = str(data.get("category", "general")).strip()
        source = str(data.get("source", "user")).strip()
        tags = data.get("tags", "")

        if not title:
            return JSONResponse(
                {"error": "Memory title required"},
                status_code=400
            )

        if isinstance(tags, list):
            tags = ", ".join(str(tag) for tag in tags)
        else:
            tags = str(tags)

        try:
            importance = int(data.get("importance", 3))
        except (TypeError, ValueError):
            return JSONResponse(
                {"error": "Importance must be an integer from 1 to 5"},
                status_code=400
            )

        if not 1 <= importance <= 5:
            return JSONResponse(
                {"error": "Importance must be between 1 and 5"},
                status_code=400
            )

        with get_db() as conn:
            cursor = conn.execute("""
                INSERT INTO notes (
                    title, content, category, source,
                    importance, tags, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                title, content, category, source,
                importance, tags
            ))

            memory_id = cursor.lastrowid

            row = conn.execute(
                "SELECT * FROM notes WHERE id = ?",
                (memory_id,)
            ).fetchone()

        return JSONResponse({
            "message": "Memory saved",
            "memory": dict(row)
        }, status_code=201)

    except Exception as e:
        return JSONResponse(
            {"error": str(e)},
            status_code=400
        )


async def get_memories(request):
    import re

    q = request.query_params.get("q")
    if q is None:
        q = request.query_params.get("query", "")
    q = q.strip()

    category = request.query_params.get("category", "").strip()

    try:
        limit = max(1, min(
            int(request.query_params.get("limit", 50)), 100
        ))
    except ValueError:
        return JSONResponse(
            {"error": "Invalid limit"},
            status_code=400
        )

    stop_words = {
        "the", "and", "for", "with", "from", "that",
        "this", "have", "has", "are", "was", "were",
        "you", "your", "help", "please", "about",
        "what", "when", "where", "how", "can", "me",
        "my", "into", "prepare"
    }

    words = re.findall(r"[a-zA-Z0-9]+", q.lower())
    words = list(dict.fromkeys(
        word for word in words
        if len(word) > 2 and word not in stop_words
    ))

    sql = "SELECT * FROM notes WHERE 1=1"
    params = []

    for word in words[:8]:
        sql += """
            AND (
                LOWER(title) LIKE ?
                OR LOWER(content) LIKE ?
                OR LOWER(category) LIKE ?
                OR LOWER(tags) LIKE ?
            )
        """
        pattern = f"%{word}%"
        params.extend([pattern, pattern, pattern, pattern])

    if category:
        sql += " AND category = ?"
        params.append(category)

    sql += " ORDER BY importance DESC, id DESC LIMIT ?"
    params.append(limit)

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()

    return JSONResponse({
        "total": len(rows),
        "memories": [dict(row) for row in rows]
    })


# DEPARTMENT API

async def get_departments(request):
    return JSONResponse({
        "total": len(get_all_departments()),
        "departments": get_all_departments()
    })


# CONVERSATION API

async def get_conversations(request):
    try:
        limit = int(request.query_params.get("limit", 50))
        return JSONResponse({
            "conversations": list_conversations(limit)
        })
    except ValueError:
        return JSONResponse(
            {"error": "Invalid limit"},
            status_code=400
        )


async def get_conversation_messages(request):
    conversation_id = request.path_params["conversation_id"]

    with get_db() as conn:
        exists = conn.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

    if exists is None:
        return JSONResponse(
            {"error": "Conversation not found"},
            status_code=404
        )

    messages = get_messages(conversation_id)

    return JSONResponse({
        "conversation_id": conversation_id,
        "total": len(messages),
        "messages": messages
    })


# CENTRAL BRAIN CHAT API

from core.central_brain_v3 import coordinate_request

from core.central_brain_v4 import coordinate_request_v4


# MY_SOUL_AI_RESEARCH_API_V1
async def research_api(request):
    from starlette.responses import JSONResponse
    from core.research_engine import research
    from core.ai_gateway import GatewayError

    # Until authentication is implemented, permit
    # only direct loopback connections.
    client = request.client
    if client is None or client.host not in (
        "127.0.0.1", "::1"
    ):
        return JSONResponse(
            {"error": "Local access only"},
            status_code=403
        )

    try:
        if request.headers.get(
            "content-type", ""
        ).split(";")[0].strip().lower() != "application/json":
            return JSONResponse(
                {"error": "JSON required"},
                status_code=415
            )

        body = await request.body()

        if len(body) > 40000:
            return JSONResponse(
                {"error": "Request too large"},
                status_code=413
            )

        import json
        data = json.loads(body)

        if not isinstance(data, dict):
            raise ValueError("JSON object required")

        question = data.get("question")
        sources = data.get("sources")
        department_id = data.get("department_id")

        if (
            not isinstance(question, str)
            or not question.strip()
            or len(question) > 4000
        ):
            raise ValueError("Invalid research question")

        if not isinstance(sources, list):
            raise ValueError("Sources must be a list")

        if not 1 <= len(sources) <= 5:
            raise ValueError("Provide 1 to 5 sources")

        for source in sources:
            if not isinstance(source, dict):
                raise ValueError("Invalid source")

            for field, maximum in (
                ("title", 200),
                ("content", 6000),
                ("url", 1000)
            ):
                value = source.get(field, "")
                if not isinstance(value, str):
                    raise ValueError("Invalid source field")
                if len(value) > maximum:
                    raise ValueError("Source field too long")

        if department_id is not None and (
            not isinstance(department_id, str)
            or len(department_id) > 100
        ):
            raise ValueError("Invalid department")

        import asyncio
        result = await asyncio.to_thread(
            research,
            question,
            sources,
            department_id
        )

        return JSONResponse(result)

    except (ValueError, TypeError) as error:
        return JSONResponse(
            {"error": str(error)},
            status_code=400
        )

    except GatewayError:
        return JSONResponse(
            {"error": "AI research provider unavailable"},
            status_code=503
        )

    except Exception:
        return JSONResponse(
            {"error": "Research request failed"},
            status_code=500
        )



# MY_SOUL_AI_DISCOVERY_API_V1
async def discovery_api(request):
    import asyncio
    import json
    from starlette.responses import JSONResponse
    from core.source_discovery import (
        discover_and_research,
        DiscoveryError
    )
    from core.ai_gateway import GatewayError

    client = request.client

    if client is None or client.host not in (
        "127.0.0.1", "::1"
    ):
        return JSONResponse(
            {"error": "Local access only"},
            status_code=403
        )

    if request.headers.get(
        "content-type", ""
    ).split(";")[0].strip().lower() != "application/json":
        return JSONResponse(
            {"error": "JSON required"},
            status_code=415
        )

    try:
        body = await request.body()

        if len(body) > 5000:
            return JSONResponse(
                {"error": "Request too large"},
                status_code=413
            )

        data = json.loads(body)

        if not isinstance(data, dict):
            raise ValueError("JSON object required")

        question = data.get("question")
        department = data.get("department_id")
        limit = data.get("limit", 3)

        if (
            not isinstance(question, str)
            or not question.strip()
            or len(question) > 300
        ):
            raise ValueError("Invalid question")

        if department is not None and (
            not isinstance(department, str)
            or len(department) > 100
        ):
            raise ValueError("Invalid department")

        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Invalid source limit")

        result = await asyncio.to_thread(
            discover_and_research,
            question,
            department,
            limit
        )

        return JSONResponse(result)

    except (ValueError, TypeError) as error:
        return JSONResponse(
            {"error": str(error)},
            status_code=400
        )

    except DiscoveryError:
        return JSONResponse(
            {"error": "Source discovery unavailable"},
            status_code=502
        )

    except GatewayError:
        return JSONResponse(
            {"error": "AI provider unavailable"},
            status_code=503
        )

    except Exception:
        return JSONResponse(
            {"error": "Research discovery failed"},
            status_code=500
        )



# MY_SOUL_AI_VERIFY_API_V1
async def verification_api(request):
    import asyncio
    import json
    from starlette.responses import JSONResponse
    from core.evidence_verifier import compare_evidence
    from core.ai_gateway import GatewayError

    client = request.client
    if client is None or client.host not in ("127.0.0.1", "::1"):
        return JSONResponse(
            {"error": "Local access only"},
            status_code=403
        )

    content_type = request.headers.get(
        "content-type", ""
    ).split(";")[0].strip().lower()

    if content_type != "application/json":
        return JSONResponse(
            {"error": "JSON required"},
            status_code=415
        )

    try:
        length = request.headers.get("content-length")
        if length and int(length) > 40000:
            return JSONResponse(
                {"error": "Request too large"},
                status_code=413
            )

        chunks = bytearray()
        async for chunk in request.stream():
            chunks.extend(chunk)
            if len(chunks) > 40000:
                return JSONResponse(
                    {"error": "Request too large"},
                    status_code=413
                )

        data = json.loads(chunks)

        if not isinstance(data, dict):
            raise ValueError("JSON object required")

        department = data.get("department_id")
        if department is not None and (
            not isinstance(department, str)
            or len(department) > 100
        ):
            raise ValueError("Invalid department")

        result = await asyncio.to_thread(
            compare_evidence,
            data.get("question"),
            data.get("sources"),
            department
        )

        return JSONResponse(result)

    except (ValueError, TypeError) as error:
        return JSONResponse(
            {"error": str(error)},
            status_code=400
        )

    except GatewayError:
        return JSONResponse(
            {"error": "AI provider unavailable"},
            status_code=503
        )

    except Exception:
        return JSONResponse(
            {"error": "Evidence comparison failed"},
            status_code=500
        )



# MY_SOUL_AI_AUTO_VERIFY_V1
async def auto_verification_api(request):
    import asyncio
    import json

    from starlette.responses import JSONResponse
    from core.auto_verification import auto_verify
    from core.source_discovery import DiscoveryError
    from core.ai_gateway import GatewayError

    client = request.client

    if client is None or client.host not in (
        "127.0.0.1", "::1"
    ):
        return JSONResponse(
            {"error": "Local access only"},
            status_code=403
        )

    content_type = request.headers.get(
        "content-type", ""
    ).split(";")[0].strip().lower()

    if content_type != "application/json":
        return JSONResponse(
            {"error": "JSON required"},
            status_code=415
        )

    try:
        body = bytearray()

        async for chunk in request.stream():
            body.extend(chunk)

            if len(body) > 5000:
                return JSONResponse(
                    {"error": "Request too large"},
                    status_code=413
                )

        data = json.loads(body)

        if not isinstance(data, dict):
            raise ValueError("JSON object required")

        question = data.get("question")
        department = data.get("department_id")
        limit = data.get("limit", 3)

        if (
            not isinstance(question, str)
            or not question.strip()
            or len(question) > 300
        ):
            raise ValueError("Invalid question")

        if department is not None and (
            not isinstance(department, str)
            or len(department) > 100
        ):
            raise ValueError("Invalid department")

        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Invalid source limit")

        result = await asyncio.to_thread(
            auto_verify,
            question,
            department,
            limit
        )

        return JSONResponse(result)

    except (ValueError, TypeError) as error:
        return JSONResponse(
            {"error": str(error)},
            status_code=400
        )

    except DiscoveryError:
        return JSONResponse(
            {"error": "Source discovery unavailable"},
            status_code=502
        )

    except GatewayError:
        return JSONResponse(
            {"error": "AI provider unavailable"},
            status_code=503
        )

    except Exception:
        return JSONResponse(
            {"error": "Automatic verification failed"},
            status_code=500
        )



# MY_SOUL_AI_MULTI_SOURCE_V1
async def multi_source_api(request):
    import asyncio
    import json
    from starlette.responses import JSONResponse
    from core.multi_source import multi_source_verify
    from core.ai_gateway import GatewayError

    client = request.client

    if client is None or client.host not in (
        "127.0.0.1", "::1"
    ):
        return JSONResponse(
            {"error": "Local access only"},
            status_code=403
        )

    content_type = request.headers.get(
        "content-type", ""
    ).split(";")[0].strip().lower()

    if content_type != "application/json":
        return JSONResponse(
            {"error": "JSON required"},
            status_code=415
        )

    try:
        body = bytearray()

        async for chunk in request.stream():
            body.extend(chunk)

            if len(body) > 5000:
                return JSONResponse(
                    {"error": "Request too large"},
                    status_code=413
                )

        data = json.loads(body)

        if not isinstance(data, dict):
            raise ValueError("JSON object required")

        result = await asyncio.to_thread(
            multi_source_verify,
            data.get("question"),
            data.get("department_id"),
            data.get("limit", 3)
        )

        return JSONResponse(result)

    except (ValueError, TypeError) as error:
        return JSONResponse(
            {"error": str(error)},
            status_code=400
        )

    except GatewayError:
        return JSONResponse(
            {"error": "AI provider unavailable"},
            status_code=503
        )

    except Exception:
        return JSONResponse(
            {"error": "Multi-source research failed"},
            status_code=500
        )


async def chat(request):
    try:
        data = await request.json()

        if not isinstance(data, dict):
            return JSONResponse(
                {"error": "JSON object required"},
                status_code=400
            )

        message = str(data.get("message", "")).strip()

        if not message:
            return JSONResponse(
                {"error": "Message cannot be empty"},
                status_code=400
            )

        if len(message) > 10000:
            return JSONResponse(
                {"error": "Message exceeds 10000 characters"},
                status_code=400
            )

        department_id = data.get("department_id")
        conversation_id = data.get("conversation_id")

        if conversation_id is not None:
            try:
                conversation_id = int(conversation_id)
            except (TypeError, ValueError):
                return JSONResponse(
                    {"error": "Invalid conversation ID"},
                    status_code=400
                )

        # Prepare and route before saving the message.
        prepared = coordinate_request_v4(message, department_id)  # MY_SOUL_AI_CENTRAL_BRAIN_V4_CHAT_V1  # MY_SOUL_AI_CENTRAL_BRAIN_V3_CHAT_V1

        # Create a conversation when one was not supplied.
        if conversation_id is None:
            conversation = create_conversation(message[:60])
            conversation_id = conversation["id"]

        user_record = add_message(
            conversation_id,
            "user",
            message,
            prepared["department"]["id"]
        )

        # MY SOUL AI Gateway v1: run blocking I/O off the event loop.
        # Build context from saved messages and relevant memories.
        history = get_messages(conversation_id, limit=12)
        gateway_messages = build_context(
            message,
            prepared["department"],
            memories=(
                prepared["relevant_memories"]
                if os.environ.get("MY_SOUL_AI_SHARE_MEMORIES") == "1"
                else []
            ),
            history=history
        )
        if prepared["department"]["id"] == "upsc":
            from core.csat_bridge import verified_csat_context
            verified = verified_csat_context(message)
            if verified:
                gateway_messages.insert(1, {
                    "role": "system",
                    "content": (
                        "Trusted local CSAT arithmetic result. "
                        "Use this exact result when answering the current "
                        "calculation; do not describe unrelated calculations "
                        "as verified. " + verified
                    )
                })

        try:
            assistant_text, ai_connected = await asyncio.to_thread(
                generate, gateway_messages
            )
            chat_status = "generated" if ai_connected else "mock"
        except GatewayError:
            assistant_text = (
                "Your request has been received and routed to "
                + prepared["department"]["name"]
                + ". The AI gateway is currently unavailable."
            )
            ai_connected = False
            chat_status = "gateway_unavailable"

        assistant_record = add_message(
            conversation_id,
            "assistant",
            assistant_text,
            prepared["department"]["id"]
        )

        return JSONResponse({
            "conversation_id": conversation_id,
            "department": prepared["department"],
            "routing_method": prepared["routing_method"],
            "relevant_memories": prepared["relevant_memories"],
            "ai_connected": ai_connected,
            "status": chat_status,
            "messages": {
                "user": user_record,
                "assistant": assistant_record
            }
        }, status_code=200)

    except ValueError as e:
        status = 404 if str(e) == "Conversation not found" else 400
        return JSONResponse(
            {"error": str(e)},
            status_code=status
        )

    except Exception as e:
        return JSONResponse(
            {"error": str(e)},
            status_code=500
        )


# MY_SOUL_AI_UPSC_PROGRESS_API_V1
async def get_upsc_progress(request):
    from core.upsc_progress import progress_summary
    try:
        result = await asyncio.to_thread(progress_summary)
        return JSONResponse(result)
    except Exception:
        return JSONResponse(
            {"error": "UPSC progress temporarily unavailable"},
            status_code=500
        )




async def upsc_dashboard_page(request):
    from starlette.responses import HTMLResponse
    from pathlib import Path
    page = (
        Path(__file__).resolve().parent
        / 'upsc_dashboard.html'
    )
    return HTMLResponse(
        page.read_text(encoding='utf-8')
    )


# MY_SOUL_AI_UPSC_ANALYTICS_API_V1
async def get_upsc_analytics(request):
    import asyncio
    from starlette.responses import JSONResponse
    from core.upsc_analytics import analytics_summary

    return JSONResponse(
        await asyncio.to_thread(analytics_summary)
    )


# MY_SOUL_AI_UPSC_STUDY_PLAN_API_V1
async def get_upsc_study_plan(request):
    import asyncio
    from starlette.responses import JSONResponse
    from core.upsc_planner import build_study_plan

    try:
        limit = int(
            request.query_params.get("limit", "10")
        )
        if not 1 <= limit <= 50:
            raise ValueError("Invalid limit")
    except ValueError:
        return JSONResponse(
            {
                "error":
                "limit must be an integer from 1 to 50"
            },
            status_code=400
        )

    result = await asyncio.to_thread(
        build_study_plan,
        limit=limit
    )
    return JSONResponse(result)


# MY_SOUL_AI_UPSC_DAILY_SCHEDULE_API_V1
async def get_upsc_daily_schedule(request):
    import asyncio
    from starlette.responses import JSONResponse
    from core.upsc_scheduler import build_daily_schedule

    params = request.query_params

    try:
        start = params.get("start_time", "06:00")
        study = int(
            params.get("study_minutes", "180")
        )
        breaks = int(
            params.get("break_minutes", "10")
        )

        if (
            not 30 <= study <= 720
            or not 0 <= breaks <= 60
        ):
            raise ValueError("Invalid duration")

        result = await asyncio.to_thread(
            build_daily_schedule,
            start_time=start,
            study_minutes=study,
            break_minutes=breaks
        )

    except (ValueError, TypeError):
        return JSONResponse(
            {
                "error":
                "Invalid schedule parameters. "
                "Use start_time=HH:MM, "
                "study_minutes=30..720, "
                "break_minutes=0..60"
            },
            status_code=400
        )

    return JSONResponse(result)

app = Starlette(
    debug=False,
    routes=[
        Route("/", home),
        Route("/health", health),

        Route("/notes", create_note, methods=["POST"]),
        Route("/notes", get_notes, methods=["GET"]),
        Route("/notes/{note_id:int}", get_note, methods=["GET"]),
        Route("/notes/{note_id:int}", delete_note, methods=["DELETE"]),

        Route("/memories", create_memory, methods=["POST"]),
        Route("/memories", get_memories, methods=["GET"]),

        Route("/departments", get_departments, methods=["GET"]),

        Route("/conversations", get_conversations, methods=["GET"]),
        Route(
            "/conversations/{conversation_id:int}/messages",
            get_conversation_messages,
            methods=["GET"]
        ),

        Route("/research/multi-verify", multi_source_api, methods=["POST"]),
        Route("/research/auto-verify", auto_verification_api, methods=["POST"]),
        Route("/research/verify", verification_api, methods=["POST"]),
        Route("/research/discover", discovery_api, methods=["POST"]),
        Route("/research", research_api, methods=["POST"]),
        Route("/chat", chat, methods=["POST"]),
        Route("/upsc/dashboard", upsc_dashboard_page, methods=["GET"]),
        Route("/upsc/analytics", get_upsc_analytics, methods=["GET"]),
        Route("/upsc/study-plan", get_upsc_study_plan, methods=["GET"]),
        Route("/upsc/daily-schedule", get_upsc_daily_schedule, methods=["GET"]),
        Route("/upsc/progress", get_upsc_progress, methods=["GET"]),
        Route("/upsc/practice", practice_api, methods=["POST"]),
        Route("/upsc/topics", topic_api, methods=["POST"]),
        Route("/upsc/revisions", revision_api, methods=["POST"]),
        Route("/upsc/revisions/{revision_id:int}/complete", complete_revision_api, methods=["POST"])
    ]
)


# MY_SOUL_AI_CHAT_UI_V1
async def chat_ui(request):
    from pathlib import Path
    from starlette.responses import FileResponse
    return FileResponse(
        Path(__file__).resolve().parent / 'chat.html'
    )

# MY_SOUL_AI_CHAT_UI_ROUTE_FIXED
app.add_route('/chat-ui', chat_ui, methods=['GET'])
