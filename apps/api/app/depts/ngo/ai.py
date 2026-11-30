"""AI drafting for the NGO workspace, with built-in text when no real AI is connected.

Only programme text and aggregate numbers are sent: never volunteer personal data.
"""

from sqlalchemy.orm import Session

from app.config import get_settings
from app.depts import kit
from app.depts.ngo.schemas import AiSource


def write(session: Session, system: str, prompt: str, fallback: str) -> tuple[str, AiSource]:
    """(text, source): the AI's answer, or `fallback` with the mock provider or an outage."""
    if get_settings().ai_provider == "mock":
        session.commit()
        return fallback, "mock"
    answer = kit.ask_ai(session, system, prompt)  # ends the transaction first
    if answer.connected and answer.text.strip():
        return answer.text.strip(), "ai"
    return fallback, "unavailable"
