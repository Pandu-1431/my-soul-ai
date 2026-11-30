"""F9 Business & Project Management (M9): clients, projects, kanban tasks, invoices."""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.depts.f9 import clock, logic
from app.depts.f9.schemas import Invoice
from app.models import DepartmentItem, User

BASE = "/api/d/f9"
TODAY = date(2026, 11, 20)
REAL_TODAY = clock.today


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock, "today", lambda at=None: TODAY)


def create(client: TestClient, kind: str, title: str, **data: Any) -> dict[str, Any]:
    response = client.post(f"{BASE}/items", json={"kind": kind, "title": title, "data": data})
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def new_client(client: TestClient, name: str = "Acme Traders") -> dict[str, Any]:
    return create(client, "client", name, contact_name="Ravi", email="ravi@acme.example")


def new_invoice(
    client: TestClient, client_id: int, number: str, items: list[dict[str, Any]], **extra: Any
) -> dict[str, Any]:
    return create(
        client,
        "invoice",
        f"Invoice {number}",
        client_id=client_id,
        number=number,
        issued_on="2026-11-01",
        items=items,
        **extra,
    )


def patch(client: TestClient, item_id: int, **body: Any) -> Any:
    return client.patch(f"{BASE}/items/{item_id}", json=body)


# CRUD and validation


def test_client_project_task_crud(client: TestClient) -> None:
    acme = new_client(client)
    assert acme["data"] == {
        "contact_name": "Ravi",
        "email": "ravi@acme.example",
        "phone": None,
        "gstin": None,
        "state_code": None,
        "address": "",
        "pincode": None,
        "payment_terms_days": 15,
        "tds_percent": "0",
        "country": "IN",
    }
    project = create(client, "project", "Website", client_id=acme["id"], budget="50000")
    assert project["data"]["status"] == "lead" and project["data"]["budget"] == "50000"
    task = create(client, "task", "Wireframes", project_id=project["id"])
    assert task["data"]["column"] == "todo"

    kinds = [i["kind"] for i in client.get(f"{BASE}/items").json()]
    assert kinds == ["task", "project", "client"]
    moved = patch(client, task["id"], data={"column": "doing"}).json()
    assert moved["data"] == {"project_id": project["id"], "column": "doing"}

    assert client.delete(f"{BASE}/items/{task['id']}").status_code == 204
    assert client.get(f"{BASE}/items/{task['id']}").status_code == 404


@pytest.mark.parametrize(
    ("kind", "data"),
    [
        ("client", {"contact_name": "  "}),
        ("client", {"contact_name": "A", "email": "not-an-email"}),
        ("client", {"contact_name": "A", "phone": "call me"}),
        ("client", {"contact_name": "A", "website": "x"}),
        ("project", {"client_id": 0}),
        ("project", {"client_id": "CLIENT", "status": "paused"}),
        ("project", {"client_id": "CLIENT", "budget": "-1"}),
        ("task", {"project_id": "PROJECT", "column": "review"}),
        ("invoice", {"client_id": "CLIENT", "number": "", "issued_on": "2026-11-01"}),
        ("invoice", {"client_id": "CLIENT", "number": "1", "issued_on": "2026-13-01"}),
        (
            "invoice",
            {
                "client_id": "CLIENT",
                "number": "1",
                "issued_on": "2026-11-01",
                "tax_percent": "28.01",
            },
        ),
        (
            "invoice",
            {"client_id": "CLIENT", "number": "1", "issued_on": "2026-11-01", "tax_percent": "-1"},
        ),
        (
            "invoice",
            {
                "client_id": "CLIENT",
                "number": "1",
                "issued_on": "2026-11-01",
                "invoice_status": "overdue",
            },
        ),
        (
            "invoice",
            {
                "client_id": "CLIENT",
                "number": "1",
                "issued_on": "2026-11-01",
                "items": [{"description": "x", "quantity": 0, "rate": 1}],
            },
        ),
        (
            "invoice",
            {
                "client_id": "CLIENT",
                "number": "1",
                "issued_on": "2026-11-01",
                "items": [{"description": "x", "quantity": 1, "rate": -0.01}],
            },
        ),
        (
            "invoice",
            {
                "client_id": "CLIENT",
                "number": "1",
                "issued_on": "2026-11-01",
                "items": [{"description": "x", "quantity": 1, "rate": "1.005"}],
            },
        ),
    ],
)
def test_invalid_records_rejected(client: TestClient, kind: str, data: dict[str, Any]) -> None:
    acme = new_client(client)
    project = create(client, "project", "P", client_id=acme["id"])
    ids = {"CLIENT": acme["id"], "PROJECT": project["id"]}
    data = {k: ids.get(v, v) if isinstance(v, str) else v for k, v in data.items()}
    response = client.post(f"{BASE}/items", json={"kind": kind, "title": "x", "data": data})
    assert response.status_code == 422, response.text


def test_boundary_values_accepted(client: TestClient) -> None:
    acme = new_client(client)
    create(client, "project", "Free", client_id=acme["id"], budget=0)
    invoice = new_invoice(
        client,
        acme["id"],
        "B-1",
        [{"description": "Gift", "quantity": "0.001", "rate": 0}],
        tax_percent=28,
    )
    assert invoice["data"]["tax_percent"] == "28"


def test_references_must_be_own_f9_records(client: TestClient, db: Session) -> None:
    acme = new_client(client)
    project = create(client, "project", "P", client_id=acme["id"])
    stranger = User(email="f9-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(
        user_id=stranger.id,
        department_id="f9",
        kind="client",
        title="Theirs",
        data={"contact_name": "X"},
    )
    other_dept = DepartmentItem(
        user_id=client_owner(db, acme["id"]),
        department_id="career",
        kind="client",
        title="C",
        data={"contact_name": "X"},
    )
    db.add_all([theirs, other_dept])
    db.flush()

    for bad in (theirs.id, other_dept.id, project["id"], 999_999):  # wrong owner/dept/kind/none
        body = {"kind": "project", "title": "x", "data": {"client_id": bad}}
        assert client.post(f"{BASE}/items", json=body).status_code == 422
        assert patch(client, project["id"], data={"client_id": bad}).status_code == 422
    body = {
        "kind": "task",
        "title": "t",
        "data": {"project_id": acme["id"]},
    }  # a client, not project
    assert client.post(f"{BASE}/items", json=body).status_code == 422
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    assert client.get(f"{BASE}/invoices/{theirs.id}/totals").status_code == 404


def client_owner(db: Session, item_id: int) -> int:
    item = db.get(DepartmentItem, item_id)
    assert item is not None
    return item.user_id


def test_referenced_records_cannot_be_deleted(client: TestClient) -> None:
    acme = new_client(client)
    project = create(client, "project", "P", client_id=acme["id"])
    task = create(client, "task", "T", project_id=project["id"])

    response = client.delete(f"{BASE}/items/{project['id']}")
    assert response.status_code == 409 and "1 task" in response.json()["detail"]
    assert client.delete(f"{BASE}/items/{acme['id']}").status_code == 409
    assert client.delete(f"{BASE}/items/{task['id']}").status_code == 204
    assert client.delete(f"{BASE}/items/{project['id']}").status_code == 204
    assert client.delete(f"{BASE}/items/{acme['id']}").status_code == 204


def test_invoice_numbers_are_unique(client: TestClient) -> None:
    acme = new_client(client)
    first = new_invoice(client, acme["id"], "F9-001", [])
    second = new_invoice(client, acme["id"], "F9-002", [])
    body = {
        "kind": "invoice",
        "title": "dup",
        "data": {"client_id": acme["id"], "number": "F9-001", "issued_on": "2026-11-02"},
    }
    assert client.post(f"{BASE}/items", json=body).status_code == 409
    assert patch(client, second["id"], data={"number": "F9-001"}).status_code == 409
    assert (
        patch(client, first["id"], data={"number": "F9-001", "tax_percent": 5}).status_code == 200
    )


# Exact money


def test_invoice_totals_hand_worked(client: TestClient) -> None:
    acme = new_client(client)
    invoice = new_invoice(
        client,
        acme["id"],
        "F9-010",
        [
            {"description": "Design", "quantity": 3, "rate": "1250.50"},  # 3751.50
            {"description": "Hosting", "quantity": "0.5", "rate": "999.99"},  # 499.995 -> 500.00
            {"description": "Support", "quantity": "1.333", "rate": "10"},  # 13.33
        ],
        tax_percent=18,
    )
    totals = client.get(f"{BASE}/invoices/{invoice['id']}/totals").json()
    assert [line["amount"] for line in totals["lines"]] == ["3751.50", "500.00", "13.33"]
    # subtotal 4264.83; tax 18% = 767.6694 -> 767.67; total 5032.50
    assert (totals["subtotal"], totals["tax"], totals["total"]) == ("4264.83", "767.67", "5032.50")
    assert totals["number"] == "F9-010" and totals["invoice_status"] == "draft"


@pytest.mark.parametrize(
    ("items", "tax", "expected"),
    [
        ([], 0, ("0.00", "0.00", "0.00")),
        # 5% of 2.50 = 0.125: half-up gives 0.13 (banker's rounding would give 0.12)
        ([{"description": "a", "quantity": 1, "rate": "2.50"}], 5, ("2.50", "0.13", "2.63")),
        # 0.1 + 0.2 must be exactly 0.30 (floats give 0.30000000000000004)
        (
            [
                {"description": "a", "quantity": 1, "rate": "0.10"},
                {"description": "b", "quantity": 1, "rate": "0.20"},
            ],
            0,
            ("0.30", "0.00", "0.30"),
        ),
        # 0.005 per line rounds up to 0.01 on each line: 2 lines -> 0.02
        (
            [
                {"description": "a", "quantity": "0.5", "rate": "0.01"},
                {"description": "b", "quantity": "0.5", "rate": "0.01"},
            ],
            0,
            ("0.02", "0.00", "0.02"),
        ),
        # 28% of 99999.99 = 27999.9972 -> 28000.00
        (
            [{"description": "a", "quantity": 1, "rate": "99999.99"}],
            28,
            ("99999.99", "28000.00", "127999.99"),
        ),
        ([{"description": "a", "quantity": 2, "rate": 0}], "12.5", ("0.00", "0.00", "0.00")),
    ],
)
def test_totals_edge_cases(
    items: list[dict[str, Any]], tax: Any, expected: tuple[str, ...]
) -> None:
    invoice = Invoice.model_validate(
        {
            "client_id": 1,
            "number": "x",
            "issued_on": "2026-11-01",
            "items": items,
            "tax_percent": tax,
        }
    )
    _, subtotal, tax_amount, total = logic.totals(invoice)
    assert (str(subtotal), str(tax_amount), str(total)) == expected


def test_money_rounds_half_up() -> None:
    assert logic.money(Decimal("2.345")) == Decimal("2.35")
    assert logic.money(Decimal("2.344999")) == Decimal("2.34")
    assert logic.money(Decimal("-0.005")) == Decimal("-0.01")


# Paid date and sending


def test_paid_on_is_set_when_paid_and_cleared_otherwise(client: TestClient) -> None:
    acme = new_client(client)
    invoice = new_invoice(client, acme["id"], "P-1", [])
    sent = patch(client, invoice["id"], data={"invoice_status": "sent"}).json()
    assert (sent["data"]["invoice_status"], sent["data"]["paid_on"]) == ("sent", None)
    paid = patch(client, invoice["id"], data={"invoice_status": "paid"}).json()
    assert paid["data"]["paid_on"] == "2026-11-20"
    # Editing a paid invoice keeps its paid date
    again = patch(client, invoice["id"], data={"tax_percent": 5}).json()
    assert again["data"]["paid_on"] == "2026-11-20"
    back = patch(client, invoice["id"], data={"invoice_status": "draft"}).json()
    assert back["data"]["paid_on"] is None


def test_marking_sent_creates_no_approval_or_email(client: TestClient, db: Session) -> None:
    from app.models import Approval

    acme = new_client(client)
    invoice = new_invoice(client, acme["id"], "S-1", [])
    before = db.query(Approval).count()
    assert patch(client, invoice["id"], data={"invoice_status": "sent"}).status_code == 200
    assert db.query(Approval).count() == before


def test_india_date_crosses_month_before_utc() -> None:
    # 18:30 UTC is midnight in India (UTC+05:30)
    assert REAL_TODAY(datetime(2026, 11, 30, 18, 29, tzinfo=UTC)) == date(2026, 11, 30)
    assert REAL_TODAY(datetime(2026, 11, 30, 18, 30, tzinfo=UTC)) == date(2026, 12, 1)


# Board and summary


def test_project_board_groups_tasks_by_column(client: TestClient) -> None:
    acme = new_client(client)
    website = create(client, "project", "Website", client_id=acme["id"], status="active")
    other = create(client, "project", "App", client_id=acme["id"])
    a = create(client, "task", "A", project_id=website["id"])
    b = create(client, "task", "B", project_id=website["id"], column="doing")
    c = create(client, "task", "C", project_id=website["id"], column="done")
    create(client, "task", "Elsewhere", project_id=other["id"])
    patch(client, a["id"], data={"column": "done"})

    board = client.get(f"{BASE}/projects/{website['id']}/board").json()
    assert board["project"]["id"] == website["id"]
    assert board["client"]["id"] == acme["id"]
    assert [t["id"] for t in board["todo"]] == []
    assert [t["id"] for t in board["doing"]] == [b["id"]]
    assert [t["id"] for t in board["done"]] == [a["id"], c["id"]]
    assert client.get(f"{BASE}/projects/{acme['id']}/board").status_code == 404  # a client


def test_summary_hand_worked(client: TestClient) -> None:
    acme = new_client(client)
    for status in ("active", "active", "lead", "on_hold", "done"):
        create(client, "project", status, client_id=acme["id"], status=status)
    line = [{"description": "Work", "quantity": 1, "rate": "1000"}]
    # Sent: 1000 + 18% = 1180.00 and 1000 + 0% = 1000.00 -> outstanding 2180.00
    new_invoice(client, acme["id"], "S1", line, tax_percent=18, invoice_status="sent")
    new_invoice(client, acme["id"], "S2", line, invoice_status="sent")
    new_invoice(client, acme["id"], "D1", line)  # draft: not owed yet
    # Paid this month (paid_on set to TODAY): 1050.00; paid last month: excluded
    new_invoice(client, acme["id"], "P1", line, tax_percent=5, invoice_status="paid")
    new_invoice(client, acme["id"], "P0", line, invoice_status="paid", paid_on="2026-10-31")
    # Paid in the same month of another year: excluded
    new_invoice(client, acme["id"], "P2", line, invoice_status="paid", paid_on="2025-11-15")

    summary = client.get(f"{BASE}/summary").json()
    assert summary == {
        "active_projects": 2,
        "outstanding": "2180.00",
        "outstanding_invoices": 2,
        "paid_this_month": "1050.00",
        "paid_invoices_this_month": 1,
        "month": "2026-11",
    }


def test_summary_empty(client: TestClient) -> None:
    summary = client.get(f"{BASE}/summary").json()
    assert (summary["active_projects"], summary["outstanding"], summary["paid_this_month"]) == (
        0,
        "0.00",
        "0.00",
    )


def test_summary_ignores_other_users(client: TestClient, db: Session) -> None:
    stranger = User(email="f9-other@example.com")
    db.add(stranger)
    db.flush()
    db.add(
        DepartmentItem(
            user_id=stranger.id,
            department_id="f9",
            kind="invoice",
            title="x",
            data={
                "client_id": 1,
                "number": "Z",
                "issued_on": "2026-11-01",
                "items": [{"description": "x", "quantity": "1", "rate": "500"}],
                "tax_percent": "0",
                "invoice_status": "sent",
                "paid_on": None,
            },
        )
    )
    db.flush()
    assert client.get(f"{BASE}/summary").json()["outstanding"] == "0.00"
