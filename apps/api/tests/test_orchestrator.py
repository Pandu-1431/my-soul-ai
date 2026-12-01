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
