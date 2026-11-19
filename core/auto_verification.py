
"""MY SOUL AI — Automatic discovery and comparison v1."""

from core.source_discovery import discover_sources
from core.evidence_verifier import compare_evidence


def auto_verify(question, department_id=None, limit=3):
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question required")

    if len(question) > 300:
        raise ValueError("Question too long")

    if type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError("Source limit must be 1 to 5")

    sources = discover_sources(question, limit)

    if not sources:
        return {
            "status": "no_sources",
            "ai_connected": False,
            "answer": "No usable public source text found.",
            "sources": [],
            "verification": {
                "method": "no_evidence",
                "independently_verified": False
            }
        }

    result = compare_evidence(
        question,
        sources,
        department_id=department_id
    )

    result["discovery"] = {
        "provider": "Wikipedia",
        "source_count": len(sources),
        "method": "public_api"
    }

    result["verification"] = {
        "method": "ai_assisted_text_comparison",
        "comparison_performed": result["ai_connected"],
        "independently_verified": False,
        "independent_publishers_verified": False,
        "human_review_required": True
    }

    return result
