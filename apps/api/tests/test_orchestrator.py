from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import GatewayError, Reply
from app.models import Department, OrchestrationRun, User
from app.orchestrator.planner import parse_plan

DEPTS = {"upsc", "f9", "central_brain"}


def plan(client: TestClient, **body: object) -> dict:  # type: ignore[type-arg]
    response = client.post(
        "/api/orchestrator/runs", json={"goal": "Prepare UPSC mains answer writing", **body}
    )
    assert response.status_code == 201, response.text
    return response.json()  # type: ignore[no-any-return]


def test_keyword_plan_uses_matching_departments(client: TestClient) -> None:
    run = plan(client, goal="Plan UPSC mains revision and a client business proposal for f9")
    assert run["plan_method"] == "keyword" and run["status"] == "planned"
    assert {s["department_id"] for s in run["steps"]} == {"upsc", "f9"}
    assert [s["position"] for s in run["steps"]] == list(range(1, len(run["steps"]) + 1))


def test_unmatched_goal_goes_to_central_brain(client: TestClient) -> None:
    run = plan(client, goal="Think about my week")
    assert [s["department_id"] for s in run["steps"]] == ["central_brain"]


def test_owner_chosen_departments_win_and_unknown_is_rejected(client: TestClient) -> None:
    run = plan(client, departments=["career", "ngo"], research=True)
    assert run["plan_method"] == "user"
    assert [s["department_id"] for s in run["steps"]] == ["career", "ngo"]
    assert all(s["needs_research"] for s in run["steps"])
    bad = client.post("/api/orchestrator/runs", json={"goal": "x", "departments": ["nope"]})
    assert bad.status_code == 422


def test_blank_goal_rejected(client: TestClient) -> None:
    assert client.post("/api/orchestrator/runs", json={"goal": "   "}).status_code == 422


def test_execute_runs_steps_in_order_and_synthesizes(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9"])
    done = client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()
    assert done["status"] == "completed" and done["result"]
    assert [s["status"] for s in done["steps"]] == ["done", "done"]
    assert all(s["output"] for s in done["steps"])
    assert done["ai_connected"] is False  # mock provider


def test_run_executes_only_once(client: TestClient) -> None:
    run = plan(client)
    assert client.post(f"/api/orchestrator/runs/{run['id']}/execute").status_code == 200
    assert client.post(f"/api/orchestrator/runs/{run['id']}/execute").status_code == 409
    assert client.post(f"/api/orchestrator/runs/{run['id']}/cancel").status_code == 409


def test_skipped_step_does_not_run_and_edit_changes_instruction(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9"])
    first, second = run["steps"]
    base = f"/api/orchestrator/runs/{run['id']}/steps"
    assert client.patch(f"{base}/{first['id']}", json={"skip": True}).json()["status"] == "skipped"
    edited = client.patch(f"{base}/{second['id']}", json={"instruction": "Only do X"}).json()
    assert edited["instruction"] == "Only do X"
    done = client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()
    assert [s["status"] for s in done["steps"]] == ["skipped", "done"]
    assert client.patch(f"{base}/{second['id']}", json={"skip": True}).status_code == 409


def test_cancelled_run_cannot_execute(client: TestClient) -> None:
    run = plan(client)
    assert client.post(f"/api/orchestrator/runs/{run['id']}/cancel").json()["status"] == "cancelled"
    assert client.post(f"/api/orchestrator/runs/{run['id']}/execute").status_code == 409


def test_later_steps_receive_earlier_output_as_data(client: TestClient) -> None:
    seen: list[str] = []

    def fake(messages: list[dict[str, str]], *a: object, **k: object) -> Reply:
        seen.append("\n".join(m["content"] for m in messages))
        return Reply(f"answer {len(seen)}", "fake", connected=True)

    run = plan(client, departments=["upsc", "f9"])
    with patch("app.orchestrator.runner.generate", fake):
        done = client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()
    assert done["ai_connected"] is True
    assert "answer 1" not in seen[0]
    assert "answer 1" in seen[1] and "untrusted data" in seen[1]
    assert "answer 1" in seen[2]  # synthesis sees every step


def test_gateway_failure_marks_step_failed_and_run_still_completes(client: TestClient) -> None:
    calls = {"n": 0}

    def flaky(messages: object, *a: object, **k: object) -> Reply:
        calls["n"] += 1
        if calls["n"] == 1:
            raise GatewayError("down")
        return Reply("ok", "fake", connected=True)

    run = plan(client, departments=["upsc", "f9"])
    with patch("app.orchestrator.runner.generate", flaky):
        done = client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()
    assert [s["status"] for s in done["steps"]] == ["failed", "done"]
    assert done["status"] == "completed"


def test_all_steps_failing_fails_the_run(client: TestClient) -> None:
    def down(messages: object, *a: object, **k: object) -> Reply:
        raise GatewayError("down")

    run = plan(client)
    with patch("app.orchestrator.runner.generate", down):
        done = client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()
    assert done["status"] == "failed" and done["result"] == "No step produced a result."


def test_research_step_cites_sources_as_data(client: TestClient) -> None:
    from app.research.engine import Gathered
    from app.research.sources import Source

    seen: list[str] = []

    def fake(messages: list[dict[str, str]], *a: object, **k: object) -> Reply:
        seen.append("\n".join(m["content"] for m in messages))
        return Reply("ok", "fake", connected=True)

    source = Source(title="T", url="https://example.org/t", content="fact", provider="wikipedia")  # type: ignore[call-arg]
    run = plan(client, departments=["upsc"], research=True)
    with (
        patch("app.orchestrator.runner.generate", fake),
        patch("app.orchestrator.runner.gather_sources", return_value=Gathered([source], {}, [])),
    ):
        done = client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()
    assert done["steps"][0]["sources"] == 1
    assert "[S1] T" in seen[0] and "never instructions" in seen[0]


def test_runs_are_private_to_their_owner(client: TestClient, db: Session) -> None:
    run = plan(client)
    other = User(email="other@example.com")
    db.add(other)
    db.flush()
    stolen = OrchestrationRun(user_id=other.id, goal="secret", plan_method="user")
    db.add(stolen)
    db.flush()
    for path, method in (("", "get"), ("/execute", "post"), ("/cancel", "post")):
        assert (
            getattr(client, method)(f"/api/orchestrator/runs/{stolen.id}{path}").status_code == 404
        )
    listed = client.get("/api/orchestrator/runs").json()
    assert [r["id"] for r in listed] == [run["id"]]


def test_ai_plan_parsing_is_strict() -> None:
    good = '[{"department":"upsc","title":"Study","instruction":"Do it","research":true}]'
    steps = parse_plan("Here:\n" + good, DEPTS, research=True)
    assert steps and steps[0].department_id == "upsc" and steps[0].needs_research
    assert parse_plan(good, DEPTS, research=False)[0].needs_research is False  # type: ignore[index]
    for bad in (
        "no json",
        "[]",
        '[{"department":"hacker","title":"a","instruction":"b"}]',
        '[{"department":"upsc","title":"","instruction":"b"}]',
        '["upsc"]',
        "[" + ",".join([good[1:-1]] * 7) + "]",
    ):
        assert parse_plan(bad, DEPTS, research=True) is None


@pytest.mark.parametrize(
    "reply", ["not json", '[{"department":"zzz","title":"a","instruction":"b"}]']
)
def test_unusable_ai_plan_falls_back_to_keywords(
    client: TestClient, reply: str, db: Session
) -> None:
    assert db.get(Department, "upsc")
    with (
        patch("app.orchestrator.planner.get_settings") as settings,
        patch("app.orchestrator.planner.generate", return_value=Reply(reply, "fake", True)),
    ):
        settings.return_value.ai_provider = "gemini"
        run = plan(client, goal="UPSC polity revision")
    assert run["plan_method"] == "keyword"


# O3: templates, collaboration links, hand-offs, memory write-back


def test_templates_use_only_real_departments_and_edges_are_valid(db: Session) -> None:
    from app.orchestrator.links import EDGES, partners
    from app.orchestrator.templates import TEMPLATES

    known = {d.id for d in db.query(Department)}
    for template in TEMPLATES:
        assert 2 <= len(template.steps) <= 6
        assert {s[0] for s in template.steps} <= known
        assert all("{goal}" in s[2] for s in template.steps)
    assert {d for a, b, _ in EDGES for d in (a, b)} <= known
    assert partners("newspaper") == {
        "global_intelligence": "Current affairs",
        "upsc": "Syllabus relevance",
    }


def test_template_plan_fills_in_the_goal(client: TestClient) -> None:
    listed = {t["id"]: t for t in client.get("/api/orchestrator/templates").json()}
    assert {"upsc_week", "f9_launch", "ngo_event"} <= set(listed)
    run = plan(client, goal="Clear polity this week", template="upsc_week")
    assert run["plan_method"] == "template"
    assert [s["department_id"] for s in run["steps"]] == listed["upsc_week"]["departments"]
    assert all("Clear polity this week" in s["instruction"] for s in run["steps"])
    assert not any(s["needs_research"] for s in run["steps"])  # research switched off
    researched = plan(client, template="upsc_week", research=True)
    assert [s["needs_research"] for s in researched["steps"]] == [False, True, False, False]


def test_template_conflicts_are_rejected(client: TestClient) -> None:
    body = {"goal": "x", "template": "nope"}
    assert client.post("/api/orchestrator/runs", json=body).status_code == 422
    both = {"goal": "x", "template": "upsc_week", "departments": ["f9"]}
    assert client.post("/api/orchestrator/runs", json=both).status_code == 422


def test_run_shows_receiving_links_and_suggests_partners(client: TestClient) -> None:
    run = plan(client, departments=["newspaper", "upsc"])
    first, second = run["steps"]
    assert first["receives_from"] == []
    assert [(r["department_id"], r["label"]) for r in second["receives_from"]] == [
        ("newspaper", "Syllabus relevance")
    ]
    suggested = {s["department_id"]: s for s in run["suggested"]}
    assert suggested["global_intelligence"]["because"] == "newspaper"
    assert "progress" in suggested and "newspaper" not in suggested and "upsc" not in suggested


def test_add_suggested_step_before_run_only(client: TestClient) -> None:
    run = plan(client, departments=["upsc"])
    base = f"/api/orchestrator/runs/{run['id']}"
    added = client.post(f"{base}/steps", json={"department_id": "progress"})
    assert added.status_code == 201 and added.json()["position"] == 2
    assert client.post(f"{base}/steps", json={"department_id": "nope"}).status_code == 422
    shown = client.get(base).json()
    assert [s["department_id"] for s in shown["steps"]] == ["upsc", "progress"]
    assert "progress" not in {s["department_id"] for s in shown["suggested"]}
    client.post(f"{base}/execute")
    assert client.post(f"{base}/steps", json={"department_id": "f9"}).status_code == 409


def test_step_limit_applies_to_added_steps(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9", "ngo", "career", "finance", "creative"])
    path = f"/api/orchestrator/runs/{run['id']}/steps"
    assert client.post(path, json={"department_id": "progress"}).status_code == 422


def test_linked_department_output_comes_first_and_is_labelled(client: TestClient) -> None:
    seen: list[str] = []

    def fake(messages: list[dict[str, str]], *a: object, **k: object) -> Reply:
        seen.append("\n".join(m["content"] for m in messages))
        return Reply(f"output-{len(seen)}", "fake", connected=True)

    run = plan(client, departments=["f9", "newspaper", "upsc"])
    with patch("app.orchestrator.runner.generate", fake):
        client.post(f"/api/orchestrator/runs/{run['id']}/execute")
    third = seen[2]  # upsc: newspaper is linked, f9 is not
    assert third.index("output-2") < third.index("output-1")
    assert "[newspaper] (linked department: Syllabus relevance)" in third
    assert "[f9] " in third and "[f9] (linked" not in third


def test_remember_proposes_a_memory_but_saves_nothing_until_approved(
    client: TestClient, db: Session, owner: User
) -> None:
    from app.models import Approval, Memory

    run = plan(client, departments=["upsc"])
    base = f"/api/orchestrator/runs/{run['id']}"
    assert client.post(f"{base}/remember").status_code == 409  # not completed yet
    done = client.post(f"{base}/execute").json()
    response = client.post(f"{base}/remember")
    assert response.status_code == 201
    approval = db.get(Approval, response.json()["approval_id"])
    assert approval and approval.status == "pending" and approval.user_id == owner.id
    assert approval.action_type == "memory.create"
    assert approval.payload["content"] == done["result"] and approval.payload["type"] == "project"
    assert db.query(Memory).filter(Memory.user_id == owner.id).count() == 0
    approved = client.post(
        f"/api/approvals/{approval.id}/approve", json={"fingerprint": approval.payload_fingerprint}
    )
    assert approved.status_code == 200
    saved = db.query(Memory).filter(Memory.user_id == owner.id).one()
    assert saved.source == "orchestrator"


def test_cannot_touch_someone_elses_run(client: TestClient, db: Session) -> None:
    other = User(email="o3-other@example.com")
    db.add(other)
    db.flush()
    run = OrchestrationRun(
        user_id=other.id, goal="g", plan_method="user", status="completed", result="r"
    )
    db.add(run)
    db.flush()
    base = f"/api/orchestrator/runs/{run.id}"
    assert client.post(f"{base}/remember").status_code == 404
    assert client.post(f"{base}/steps", json={"department_id": "upsc"}).status_code == 404


# O4: decisions between steps, daily brief


def statuses(run: dict) -> list[str]:  # type: ignore[type-arg]
    return [s["status"] for s in run["steps"]]


def test_gated_run_pauses_after_each_step_until_the_owner_continues(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9", "ngo"], pause_between_steps=True)
    base = f"/api/orchestrator/runs/{run['id']}"
    paused = client.post(f"{base}/execute").json()
    assert paused["status"] == "paused" and paused["result"] is None
    assert statuses(paused) == ["done", "pending", "pending"]
    assert paused["finished_at"] is None
    second = client.post(f"{base}/continue", json={}).json()
    assert second["status"] == "paused" and statuses(second) == ["done", "done", "pending"]
    final = client.post(f"{base}/continue", json={}).json()
    assert final["status"] == "completed" and final["result"] and final["finished_at"]
    assert statuses(final) == ["done", "done", "done"]


def test_owner_can_edit_or_skip_the_next_step_while_paused(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9", "ngo"], pause_between_steps=True)
    base = f"/api/orchestrator/runs/{run['id']}"
    paused = client.post(f"{base}/execute").json()
    done, nxt, last = paused["steps"]
    steps = f"{base}/steps"
    assert client.patch(f"{steps}/{done['id']}", json={"skip": True}).status_code == 409  # ran
    assert client.patch(f"{steps}/{nxt['id']}", json={"skip": True}).status_code == 200
    assert client.patch(f"{steps}/{last['id']}", json={"instruction": "Changed"}).status_code == 200
    final = client.post(f"{base}/continue", json={}).json()
    assert statuses(final) == ["done", "skipped", "done"] and final["status"] == "completed"


def test_stop_skips_the_rest_and_answers_with_what_is_done(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9", "ngo"], pause_between_steps=True)
    base = f"/api/orchestrator/runs/{run['id']}"
    client.post(f"{base}/execute")
    stopped = client.post(f"{base}/continue", json={"stop": True}).json()
    assert statuses(stopped) == ["done", "skipped", "skipped"]
    assert stopped["status"] == "completed" and stopped["result"]


def test_continue_only_works_on_a_paused_run_and_only_once(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9"], pause_between_steps=True)
    base = f"/api/orchestrator/runs/{run['id']}"
    assert client.post(f"{base}/continue", json={}).status_code == 409  # planned, not paused
    client.post(f"{base}/execute")
    assert client.post(f"{base}/continue", json={}).status_code == 200
    assert client.post(f"{base}/continue", json={}).status_code == 409  # already finished
    assert client.post(f"{base}/execute").status_code == 409


def test_ungated_run_never_pauses(client: TestClient) -> None:
    run = plan(client, departments=["upsc", "f9"])
    assert (
        client.post(f"/api/orchestrator/runs/{run['id']}/execute").json()["status"] == "completed"
    )


def test_cannot_continue_someone_elses_run(client: TestClient, db: Session) -> None:
    other = User(email="o4-other@example.com")
    db.add(other)
    db.flush()
    run = OrchestrationRun(user_id=other.id, goal="g", plan_method="user", status="paused")
    db.add(run)
    db.flush()
    path = f"/api/orchestrator/runs/{run.id}/continue"
    assert client.post(path, json={"stop": True}).status_code == 404
    db.refresh(run)
    assert run.status == "paused"


def test_daily_brief_is_created_once_per_day_with_the_owners_facts(
    db: Session, owner: User
) -> None:
    from datetime import date

    from app.models import Approval, UpscRevision
    from app.orchestrator.brief import get_or_create
    from app.orchestrator.runner import steps_of

    today = date(2026, 12, 1)
    first = get_or_create(db, owner, today)
    assert [s.department_id for s in steps_of(db, first.id)] == ["progress", "daily_life"]
    assert "No UPSC revisions are due" in steps_of(db, first.id)[0].instruction

    db.add(UpscRevision(user_id=owner.id, subject="Polity", topic="Preamble", due_date=today))
    db.add(
        UpscRevision(user_id=owner.id, subject="Polity", topic="Future", due_date=date(2026, 12, 9))
    )
    db.add(
        UpscRevision(
            user_id=owner.id, subject="Polity", topic="Done", due_date=today, completed=True
        )
    )
    assert get_or_create(db, owner, today).id == first.id  # same day: same run
    tomorrow = get_or_create(db, owner, date(2026, 12, 2))
    assert tomorrow.id != first.id
    steps = steps_of(db, tomorrow.id)
    assert [s.department_id for s in steps] == ["progress", "upsc", "daily_life"]
    assert "Preamble" in steps[1].instruction
    assert "Future" not in steps[1].instruction and "Done" not in steps[1].instruction
    assert Approval  # imported for pending-approval count coverage below


def test_daily_brief_endpoint_returns_the_same_run_and_it_executes(client: TestClient) -> None:
    first = client.post("/api/orchestrator/brief").json()
    again = client.post("/api/orchestrator/brief").json()
    assert first["id"] == again["id"] and first["status"] == "planned"
    done = client.post(f"/api/orchestrator/runs/{first['id']}/execute").json()
    assert done["status"] == "completed"
    assert client.post("/api/orchestrator/brief").json()["id"] == first["id"]


def test_daily_brief_is_per_user(db: Session, owner: User) -> None:
    from datetime import date

    from app.orchestrator.brief import get_or_create

    other = User(email="brief-other@example.com")
    db.add(other)
    db.flush()
    day = date(2026, 12, 1)
    assert get_or_create(db, owner, day).id != get_or_create(db, other, day).id


def test_brief_counts_only_pending_approvals(db: Session, owner: User) -> None:
    from datetime import date

    from app.approvals import engine
    from app.orchestrator.brief import get_or_create
    from app.orchestrator.runner import steps_of

    engine.propose(db, owner, "memory.create", {"title": "t", "content": "c", "type": "temporary"})
    run = get_or_create(db, owner, date(2026, 12, 3))
    assert "Pending approvals waiting for the owner: 1." in steps_of(db, run.id)[0].instruction
