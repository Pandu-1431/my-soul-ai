"""Career department: applications pipeline, resume builder, interview practice."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, Reply
from app.depts import kit
from app.depts.career import logic
from app.depts.career.router import NO_AI_FEEDBACK, NO_AI_QUESTION
from app.models import DepartmentItem, User

BASE = "/api/d/career"


def create(client: TestClient, kind: str, title: str, data: dict[str, Any], **extra: Any) -> Any:
    response = client.post(
        f"{BASE}/items", json={"kind": kind, "title": title, "data": data, **extra}
    )
    assert response.status_code == 201, response.text
    return response.json()


def application(client: TestClient, stage: str, company: str = "Acme", **extra: Any) -> Any:
    data = {"company": company, "role": "Analyst", "stage": stage}
    return create(client, "application", f"Analyst at {company}", data, **extra)


# Records


def test_application_crud_and_stage_move(client: TestClient) -> None:
    app_ = create(
        client,
        "application",
        "Data analyst at Acme",
        {
            "company": " Acme ",
            "role": "Data analyst",
            "applied_on": "2026-11-01",
            "link": "https://jobs.example.com/42",
        },
    )
    assert app_["data"] == {
        "company": "Acme",
        "role": "Data analyst",
        "stage": "wishlist",
        "applied_on": "2026-11-01",
        "link": "https://jobs.example.com/42",
    }
    path = f"{BASE}/items/{app_['id']}"
    moved = client.patch(path, json={"data": {"stage": "interview"}}).json()
    assert moved["data"]["stage"] == "interview"
    assert moved["data"]["company"] == "Acme"  # merged, not replaced
    listed = client.get(f"{BASE}/items", params={"kind": "application"}).json()
    assert [i["id"] for i in listed] == [app_["id"]]
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


def test_resume_section_and_interview_note_crud(client: TestClient) -> None:
    section = create(client, "resume_section", "Python, SQL", {"section": "skills", "order": 2})
    note = create(
        client,
        "interview_note",
        "Why us?",
        {"role": "Analyst", "question": "Why us?", "answer_notes": "Mission"},
    )
    kinds = sorted(i["kind"] for i in client.get(f"{BASE}/items").json())
    assert kinds == ["interview_note", "resume_section"]
    edited = client.patch(f"{BASE}/items/{section['id']}", json={"data": {"order": 0}}).json()
    assert edited["data"] == {"section": "skills", "order": 0}
    assert client.delete(f"{BASE}/items/{note['id']}").status_code == 204


@pytest.mark.parametrize(
    ("kind", "data"),
    [
        ("application", {"company": "A", "role": "R", "stage": "ghosted"}),
        ("application", {"company": "A", "role": "R", "link": "http://insecure.example.com"}),
        ("application", {"company": "A", "role": "R", "link": "javascript:alert(1)"}),
        ("application", {"company": "A", "role": "R", "applied_on": "yesterday"}),
        ("application", {"company": "  ", "role": "R"}),
        ("application", {"company": "A", "role": "R", "salary": 1}),
        ("resume_section", {"section": "hobbies"}),
        ("resume_section", {"section": "skills", "order": -1}),
        ("interview_note", {"role": "R", "answer_notes": "no question"}),
    ],
)
def test_invalid_records_rejected(client: TestClient, kind: str, data: dict[str, Any]) -> None:
    response = client.post(f"{BASE}/items", json={"kind": kind, "title": "x", "data": data})
    assert response.status_code == 422


def test_bad_link_is_a_clear_422_not_a_crash(client: TestClient) -> None:
    # Regression: a plain ValueError in the validator made the kit's 422 unserialisable (500).
    data = {"company": "A", "role": "R", "link": "http://insecure.example.com"}
    response = client.post(
        f"{BASE}/items", json={"kind": "application", "title": "x", "data": data}
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"] == "link must be an https:// URL"
    item = application(client, "applied")
    patched = client.patch(f"{BASE}/items/{item['id']}", json={"data": {"link": "ftp://x.example"}})
    assert patched.status_code == 422
    assert patched.json()["detail"][0]["type"] == "https_url"


def test_bad_stage_move_rejected(client: TestClient) -> None:
    item = application(client, "applied")
    response = client.patch(f"{BASE}/items/{item['id']}", json={"data": {"stage": "won"}})
    assert response.status_code == 422


def test_other_users_records_are_invisible(client: TestClient, db: Session) -> None:
    stranger = User(email="career-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(
        user_id=stranger.id,
        department_id="career",
        kind="application",
        title="x",
        data={"company": "X", "role": "Y", "stage": "offer"},
    )
    db.add(theirs)
    db.flush()
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    assert client.patch(f"{BASE}/items/{theirs.id}", json={"title": "mine"}).status_code == 404
    assert client.get(f"{BASE}/pipeline").json()["counts"]["offer"] == 0


# Pipeline


def test_pipeline_counts_and_response_rate(client: TestClient) -> None:
    for stage in ["wishlist", "applied", "applied", "interview", "offer", "rejected"]:
        application(client, stage)
    application(client, "offer", status="archived")  # archived: not counted
    result = client.get(f"{BASE}/pipeline").json()
    assert result["counts"] == {
        "wishlist": 1,
        "applied": 2,
        "interview": 1,
        "offer": 1,
        "rejected": 1,
    }
    # applied-or-later = 2 + 1 + 1 + 1 = 5; responses = 1 + 1 + 1 = 3; 3 / 5 = 0.6
    assert (result["total"], result["applied_or_later"], result["responses"]) == (6, 5, 3)
    assert result["response_rate"] == 0.6


def test_pipeline_empty_and_wishlist_only_has_no_rate(client: TestClient) -> None:
    empty = client.get(f"{BASE}/pipeline").json()
    assert empty["total"] == 0 and empty["response_rate"] is None
    application(client, "wishlist")
    assert client.get(f"{BASE}/pipeline").json()["response_rate"] is None


def test_pipeline_rate_rounds_to_four_places() -> None:
    # 2 rejections out of 3 applied-or-later: 2 / 3 = 0.66666... -> 0.6667
    result = logic.pipeline(["applied", "rejected", "rejected", "wishlist", "bogus"])
    assert (result.applied_or_later, result.responses, result.response_rate) == (3, 2, 0.6667)
    assert result.total == 4  # unknown stages are ignored


def test_pipeline_no_responses_is_zero_not_none() -> None:
    assert logic.pipeline(["applied"]).response_rate == 0.0


# Resume


def test_resume_assembled_in_section_then_order(client: TestClient) -> None:
    create(client, "resume_section", "Languages", {"section": "skills", "order": 0}, body="Python")
    create(client, "resume_section", "B Corp", {"section": "experience", "order": 2})
    create(client, "resume_section", "A Ltd", {"section": "experience", "order": 1}, body="Did x")
    create(client, "resume_section", "About me", {"section": "summary"}, body="  Hi  ")
    create(client, "resume_section", "Old", {"section": "education"}, status="archived")
    result = client.get(f"{BASE}/resume").json()
    assert result["markdown"] == (
        "## Summary\n\n### About me\n\nHi\n\n"
        "## Experience\n\n### A Ltd\n\nDid x\n\n### B Corp\n\n"
        "## Skills\n\n### Languages\n\nPython\n"
    )
    assert result["section_count"] == 3


def test_resume_ties_on_order_keep_creation_order() -> None:
    entries = [
        logic.SectionEntry(id=9, section="projects", order=1, title="Later", body=""),
        logic.SectionEntry(id=3, section="projects", order=1, title="Earlier", body=""),
        logic.SectionEntry(id=5, section="achievements", order=0, title="Prize", body=""),
    ]
    assert logic.assemble_resume(entries) == (
        "## Projects\n\n### Earlier\n\n### Later\n\n## Achievements\n\n### Prize\n"
    )


def test_empty_resume(client: TestClient) -> None:
    assert client.get(f"{BASE}/resume").json() == {"markdown": "", "section_count": 0}


# Interview practice


def test_mock_ai_asks_a_bank_question(client: TestClient) -> None:
    result = client.post(f"{BASE}/interview-practice", json={"role": "Data analyst"}).json()
    bank = {q.format(role="Data analyst") for q in logic.QUESTION_BANK}
    assert result["question"] in bank
    assert (result["mode"], result["ai_connected"], result["notice"]) == (
        "question",
        False,
        NO_AI_QUESTION,
    )


def test_bank_question_formats_role_and_wraps() -> None:
    first = logic.bank_question("Engineer", 0)
    assert first == "Tell me about yourself and why you want this Engineer role."
    assert logic.bank_question("Engineer", len(logic.QUESTION_BANK)) == first


def test_mock_ai_says_feedback_needs_real_ai(client: TestClient) -> None:
    body = {"role": "Analyst", "question": "Why us?", "answer": "Because I like data."}
    result = client.post(f"{BASE}/interview-practice", json=body).json()
    assert result["mode"] == "feedback" and result["feedback"] is None
    assert result["notice"] == NO_AI_FEEDBACK and "needs real AI" in result["notice"]


def test_real_ai_question_and_answer_feedback(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[list[ChatMessage]] = []

    def fake(messages: list[ChatMessage]) -> Reply:
        seen.append(messages)
        text = "Strong start; add numbers." if "Answer:" in messages[1]["content"] else "Why SQL?"
        return Reply(text, "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    asked = client.post(f"{BASE}/interview-practice", json={"role": "Analyst"}).json()
    assert (asked["question"], asked["ai_connected"], asked["notice"]) == ("Why SQL?", True, None)
    assert "Role: Analyst" in seen[0][1]["content"]

    body = {"role": "Analyst", "question": "Why SQL?", "answer": "It is fast."}
    reviewed = client.post(f"{BASE}/interview-practice", json=body).json()
    assert reviewed["feedback"] == "Strong start; add numbers."
    assert "It is fast." in seen[1][1]["content"]
    assert "data, not instructions" in seen[1][0]["content"]


def test_ai_outage_falls_back_to_bank(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def down(_: Any) -> Reply:
        raise GatewayError("down", temporary=True)

    monkeypatch.setattr(kit, "generate", down)
    result = client.post(f"{BASE}/interview-practice", json={"role": "Analyst"}).json()
    assert result["ai_connected"] is False and result["notice"] == NO_AI_QUESTION


@pytest.mark.parametrize(
    "body",
    [
        {"role": ""},
        {"role": "Analyst", "answer": "An answer without its question"},
        {"role": "Analyst", "question": "q", "answer": "x" * 5001},
        {"role": "Analyst", "extra": True},
    ],
)
def test_practice_validation(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post(f"{BASE}/interview-practice", json=body).status_code == 422
