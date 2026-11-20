"""/api/d/creative: drafts, templates and AI writing with a labelled template fallback."""

from app.config import get_settings
from app.deps import CurrentUser, DbSession
from app.depts import kit
from app.depts.creative import logic
from app.depts.creative.schemas import Draft, GenerateIn, GenerateOut, Template
from app.models import DepartmentItem

router = kit.items_router("creative", {"draft": Draft, "template": Template})


@router.post("/generate", name="creative_generate")
def generate(body: GenerateIn, session: DbSession, user: CurrentUser) -> GenerateOut:
    prompt = logic.prompt_for(body.format, body.tone, body.brief)
    answer = kit.ask_ai(session, logic.SYSTEM, prompt)
    connected = answer.connected and bool(answer.text.strip())
    if connected:
        text, note = answer.text.strip(), ""
    else:
        text = logic.mock_text(body.format, body.tone, body.brief)
        note = (
            "Mock AI is active, so this is a fill-in template."
            if get_settings().ai_provider == "mock"
            else "The AI is unavailable right now, so this is a fill-in template."
        )
    result = GenerateOut(text=text, connected=connected, note=note)
    if body.save:
        draft = Draft(format=body.format, tone=body.tone, brief=body.brief)
        item = DepartmentItem(
            user_id=user.id,
            department_id="creative",
            kind="draft",
            title=body.title or logic.default_title(body.format, body.brief),
            body=text,
            data=draft.model_dump(mode="json"),
            status="open",
        )
        session.add(item)
        session.commit()
        session.refresh(item)
        result.item = kit.ItemOut.model_validate(item)
    return result
