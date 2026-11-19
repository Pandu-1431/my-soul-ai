# MY_SOUL_AI_ROUTING_V2_INTEGRATION
from core.routing_v2 import suggest_department
from departments.registry import get_department
from core.database import get_connection
import re


# Initial rule-based department routing.
# This will later be enhanced with an AI model.

KEYWORDS = {
    "global_intelligence": [
        "technology", "artificial intelligence", "ai news",
        "geopolitics", "international relations", "war",
        "earthquake", "cyclone", "global news", "robotics",
        "cybersecurity", "semiconductor", "quantum"
    ],
    "newspaper": [
        "newspaper", "current affairs", "the hindu",
        "indian express", "editorial", "news analysis"
    ],
    "upsc": [
        "upsc", "prelims", "mains", "csat", "sociology",
        "ethics", "essay", "answer writing", "syllabus",
        "mock test", "pyq"
    ],
    "progress": [
        "my progress", "study hours", "performance",
        "weakness", "learning progress", "test score"
    ],
    "career": [
        "career", "resume", "job", "interview",
        "professional skills", "employment"
    ],
    "languages": [
        "english", "hindi", "grammar", "pronunciation",
        "vocabulary", "speaking practice", "communication"
    ],
    "f9": [
        "f9", "business", "client", "company",
        "project management", "digital marketing",
        "business development"
    ],
    "ngo": [
        "vizag volunteers", "ngo", "volunteer",
        "csr", "pcod", "reuse project", "blood camp",
        "beach cleanup", "social impact"
    ],
    "finance": [
        "investment", "stock market", "shares",
        "financial statement", "company valuation",
        "personal finance", "mutual fund"
    ],
    "creative": [
        "poster", "certificate", "design",
        "social media caption", "creative",
        "presentation", "image generation"
    ],
    "daily_life": [
        "daily plan", "reminder", "habit",
        "today's tasks", "schedule", "personal task"
    ],
    "voice": [
        "voice assistant", "speech to text",
        "text to speech", "voice interaction"
    ],
    "security": [
        "security", "privacy", "permission",
        "approval", "audit log", "access control"
    ]
}


def route_request(message, department_id=None):
    if department_id:
        department = get_department(department_id)
        return {
            "department": department,
            "method": "user_selected" if department else "invalid_department"
        }

    selected = suggest_department(message)
    return {
        "department": get_department(selected),
        "method": "default" if selected == "central_brain" else "keyword_match"
    }



def retrieve_memories(query, limit=5):
    """Retrieve memories using weighted keyword relevance."""
    import re

    stop_words = {
        'the', 'and', 'for', 'with', 'from', 'that',
        'this', 'have', 'has', 'are', 'was', 'were',
        'you', 'your', 'help', 'please', 'about',
        'what', 'when', 'where', 'how', 'can', 'me',
        'my', 'into', 'prepare'
    }
    words = list(dict.fromkeys(
        w for w in re.findall(r'[a-zA-Z0-9]+', query.lower())
        if len(w) > 2 and w not in stop_words
    ))[:8]
    if not words:
        return []

    try:
        limit = max(1, min(int(limit), 20))
    except (ValueError, TypeError):
        limit = 5

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, title, content, category, tags,
                   importance, created_at
            FROM notes
        """).fetchall()

    ranked = []
    for row in rows:
        memory = dict(row)
        fields = {
            'title': str(memory.get('title') or '').lower(),
            'tags': str(memory.get('tags') or '').lower(),
            'category': str(memory.get('category') or '').lower(),
            'content': str(memory.get('content') or '').lower()
        }
        score = 0
        matches = 0

        for word in words:
            weight = sum(
                weight for field, weight in (
                    ('title', 5), ('tags', 4),
                    ('category', 3), ('content', 1)
                ) if word in fields[field]
            )
            if weight:
                matches += 1
                score += weight

        if not matches:
            continue

        try:
            importance = float(memory.get('importance') or 0)
        except (ValueError, TypeError):
            importance = 0

        ranked.append((
            score, matches, importance,
            int(memory['id']), memory
        ))

    ranked.sort(
        key=lambda item: item[:4],
        reverse=True
    )

    result = []
    for _, _, _, _, memory in ranked[:limit]:
        memory.pop('tags', None)
        result.append(memory)

    return result

def prepare_request(message, department_id=None):
    """
    Prepare a structured request for the future AI model.
    No AI API is called in this version.
    """

    routing = route_request(message, department_id)

    if routing["department"] is None:
        raise ValueError("Invalid department selected")

    memories = retrieve_memories(message)

    return {
        "message": message,
        "department": routing["department"],
        "routing_method": routing["method"],
        "relevant_memories": memories,
        "ai_connected": False,
        "status": "prepared"
    }
