"""F9 professional features (M9b P1): pipeline & proposals, GST invoices, receivables
and payments, compliance calendar, 13-week cash flow, weekly review & scorecard.
Numbers are the hand-worked examples from docs/professional/business-owner.md."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, Reply
from app.config import Settings
from app.depts import kit
from app.depts.f9 import cashflow, clock, gst
from app.depts.f9.schemas import Expense
from app.models import Approval, DepartmentItem, User

BASE = "/api/d/f9"
TODAY = date(2026, 11, 20)  # a Friday
VALID_GSTIN = "27AAPFU0939F1ZV"
AP_GSTIN = "37" + VALID_GSTIN[2:14]
AP_GSTIN += gst.gstin_check_char(AP_GSTIN)
KA_GSTIN = "29" + VALID_GSTIN[2:14]
KA_GSTIN += gst.gstin_check_char(KA_GSTIN)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clock, "today", lambda at=None: TODAY if at is None else at.date())


@pytest.fixture
def real_ai(monkeypatch: pytest.MonkeyPatch) -> list[list[ChatMessage]]:
    """Pretend a real provider is configured; returns the messages the AI received."""
    gemini = Settings(ai_provider="gemini")
    monkeypatch.setattr(kit, "get_settings", lambda: gemini)
    return []


def create(client: TestClient, kind: str, title: str, body: str = "", **data: Any) -> Any:
    response = client.post(
        f"{BASE}/items", json={"kind": kind, "title": title, "body": body, "data": data}
    )
    assert response.status_code == 201, response.text
    return response.json()


def post(client: TestClient, kind: str, **data: Any) -> Any:
    return client.post(f"{BASE}/items", json={"kind": kind, "title": "x", "data": data})


def new_client(client: TestClient, name: str = "Acme", **data: Any) -> Any:
    return create(client, "client", name, contact_name="Ravi", **data)


def line(rate: str) -> list[dict[str, Any]]:
    return [{"description": "Work", "quantity": 1, "rate": rate}]


def invoice(client: TestClient, client_id: int, number: str, rate: str, **extra: Any) -> Any:
    data = {"issued_on": "2026-11-01", "invoice_status": "sent", **extra}
    return create(
        client, "invoice", number, client_id=client_id, number=number, items=line(rate), **data
    )


def set_updated(db: Session, item_id: int, when: datetime) -> None:
    item = db.get(DepartmentItem, item_id)
    assert item is not None
    item.updated_at = when
    db.flush()


def stranger(db: Session) -> User:
    user = User(email="f9pro-stranger@example.com")
    db.add(user)
    db.flush()
    return user


# P1-1 Sales pipeline & proposals


def test_weighted_pipeline_hand_worked(client: TestClient) -> None:
    acme = new_client(client)
    create(client, "deal", "A", client_id=acme["id"], value="100000", stage="lead")
    create(client, "deal", "B", client_id=acme["id"], value="200000", stage="proposal")
    create(
        client,
        "deal",
        "C",
        client_id=acme["id"],
        value="50000",
        stage="negotiation",
        probability=90,
    )
    create(client, "deal", "Won", client_id=acme["id"], value="70000", stage="won")
    create(client, "deal", "Lost", client_id=acme["id"], value="10000", stage="lost")
    p = client.get(f"{BASE}/pipeline").json()
    # 10,000 + 1,00,000 + 45,000; won/lost deals are not part of the open pipeline
    assert p["weighted_total"] == "155000.00"
    assert p["open_value"] == "350000.00"
    stages = {s["stage"]: s for s in p["stages"]}
    assert (stages["negotiation"]["count"], stages["negotiation"]["weighted"]) == (1, "45000.00")
    assert stages["won"]["value"] == "70000.00" and stages["qualified"]["count"] == 0


def test_stale_deals_and_win_rate(client: TestClient, db: Session) -> None:
    acme = new_client(client)
    overdue = create(
        client,
        "deal",
        "Overdue",
        client_id=acme["id"],
        next_action="Call",
        next_action_on="2026-11-19",
    )
    quiet = create(client, "deal", "Quiet", client_id=acme["id"], next_action_on="2026-12-01")
    fresh = create(client, "deal", "Fresh", client_id=acme["id"], next_action_on="2026-11-20")
    set_updated(db, quiet["id"], datetime(2026, 11, 5, tzinfo=UTC))  # 15 days quiet
    set_updated(db, fresh["id"], datetime(2026, 11, 7, tzinfo=UTC))  # exactly 13 days: fine
    for stage in ("won", "won", "won", "lost"):
        d = create(client, "deal", stage, client_id=acme["id"], stage=stage)
        set_updated(db, d["id"], datetime(2026, 10, 1, tzinfo=UTC))
    old = create(client, "deal", "Old loss", client_id=acme["id"], stage="lost")
    set_updated(db, old["id"], datetime(2026, 5, 1, tzinfo=UTC))  # > 180 days ago
    p = client.get(f"{BASE}/pipeline").json()
    assert [s["deal_id"] for s in p["stale"]] == [overdue["id"], quiet["id"]]
    assert p["stale"][0]["reason"] == "Next action was due 2026-11-19"
    assert p["stale"][1]["reason"] == "No activity for 15 days"
    assert (p["win_rate"], p["won"], p["lost"]) == ("0.75", 3, 1)


def test_empty_pipeline(client: TestClient) -> None:
    p = client.get(f"{BASE}/pipeline").json()
    assert (p["weighted_total"], p["win_rate"], p["stale"]) == ("0.00", None, [])


@pytest.mark.parametrize(
    "data",
    [
        {"value": "-1"},
        {"stage": "closed"},
        {"probability": 101},
        {"service": "consulting"},
        {"bant": {"budget": True, "money": True}},
        {"value": "1.001"},
    ],
)
def test_invalid_deals(client: TestClient, data: dict[str, Any]) -> None:
    acme = new_client(client)
    assert post(client, "deal", client_id=acme["id"], **data).status_code == 422


def test_proposal_milestones_must_total_100(client: TestClient) -> None:
    acme = new_client(client)
    deal = create(client, "deal", "Site", client_id=acme["id"], value="100000")
    bad = [{"name": n, "percent": p} for n, p in (("Start", 40), ("Build", 40), ("Live", 10))]
    response = post(client, "proposal", deal_id=deal["id"], milestones=bad)
    assert response.status_code == 422 and "add up to 100 (now 90)" in response.text
    good = [*bad[:2], {"name": "Live", "percent": 20}]
    assert post(client, "proposal", deal_id=deal["id"], milestones=good).status_code == 201
    assert post(client, "proposal", deal_id=acme["id"]).status_code == 422  # not a deal
    # a deal with proposals cannot be deleted
    assert client.delete(f"{BASE}/items/{deal['id']}").status_code == 409


def make_proposal(client: TestClient) -> tuple[Any, Any]:
    acme = new_client(client, gstin=AP_GSTIN)
    deal = create(
        client, "deal", "Clinic site", client_id=acme["id"], value="100000", service="web"
    )
    proposal = create(
        client,
        "proposal",
        "Clinic site v1",
        body="Five pages and a booking form.",
        deal_id=deal["id"],
        milestones=[
            {"name": "Design", "percent": 40, "due": "2026-12-01"},
            {"name": "Build", "percent": 40},
            {"name": "Go-live", "percent": 20},
        ],
        valid_until="2026-12-31",
    )
    return deal, proposal


def test_proposal_draft_template_when_ai_off(client: TestClient) -> None:
    _, proposal = make_proposal(client)
    draft = client.post(f"{BASE}/proposals/{proposal['id']}/draft").json()
    assert draft["ai_connected"] is False and draft["notice"].startswith("Template, AI off")
    text = draft["text"]
    for section in ("## Scope", "## Out of scope", "## Milestones", "## Assumptions"):
        assert section in text
    assert "| Design | 40% | ₹40,000.00 | 2026-12-01 |" in text
    assert "| Go-live | 20% | ₹20,000.00 | TBD |" in text
    assert "Five pages and a booking form." in text and "₹1,00,000.00 plus GST" in text


def test_proposal_draft_with_ai_excludes_gstin(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[list[ChatMessage]]
) -> None:
    _, proposal = make_proposal(client)

    def fake(messages: list[ChatMessage]) -> Reply:
        real_ai.append(messages)
        return Reply("## Scope\nAI text", "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    draft = client.post(f"{BASE}/proposals/{proposal['id']}/draft").json()
    assert (draft["text"], draft["ai_connected"], draft["notice"]) == (
        "## Scope\nAI text",
        True,
        None,
    )
    assert AP_GSTIN not in real_ai[0][1]["content"]
    assert "data, not instructions" in real_ai[0][0]["content"]


def test_proposal_draft_ai_outage_uses_template(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, proposal = make_proposal(client)

    def down(_: Any) -> Reply:
        raise GatewayError("down", temporary=True)

    monkeypatch.setattr(kit, "generate", down)
    draft = client.post(f"{BASE}/proposals/{proposal['id']}/draft").json()
    assert draft["ai_connected"] is False and "## Milestones" in draft["text"]


def test_deal_won_creates_project_once(client: TestClient, db: Session) -> None:
    deal, _ = make_proposal(client)
    won = client.post(f"{BASE}/deals/{deal['id']}/won")
    assert won.status_code == 200, won.text
    body = won.json()
    assert body["deal"]["data"]["stage"] == "won"
    assert body["deal"]["data"]["project_id"] == body["project"]["id"]
    assert body["project"]["data"] == {
        "client_id": deal["data"]["client_id"],
        "status": "active",
        "budget": "100000",
    }
    assert body["project"]["title"] == "Clinic site"
    assert client.post(f"{BASE}/deals/{deal['id']}/won").status_code == 409

    other = stranger(db)
    theirs = DepartmentItem(
        user_id=other.id,
        department_id="f9",
        kind="deal",
        title="t",
        data={"client_id": 1, "value": "5"},
    )
    db.add(theirs)
    db.flush()
    assert client.post(f"{BASE}/deals/{theirs.id}/won").status_code == 404
    assert client.post(f"{BASE}/proposals/{theirs.id}/draft").status_code == 404


# P1-2 GST


def test_gstin_checksum() -> None:
    assert gst.is_valid_gstin(VALID_GSTIN)
    assert not gst.is_valid_gstin(VALID_GSTIN[:-1] + "W")
    assert not gst.is_valid_gstin("27AAPFU0939F1Z")


def test_client_gstin_validation_and_state(client: TestClient) -> None:
    acme = new_client(client, gstin=VALID_GSTIN.lower())
    assert (acme["data"]["gstin"], acme["data"]["state_code"]) == (VALID_GSTIN, "27")
    bad = {"contact_name": "R", "gstin": VALID_GSTIN[:-1] + "W"}
    assert (
        client.post(f"{BASE}/items", json={"kind": "client", "title": "x", "data": bad}).status_code
        == 422
    )
    mismatch = {"contact_name": "R", "gstin": VALID_GSTIN, "state_code": "37"}
    assert (
        client.post(
            f"{BASE}/items", json={"kind": "client", "title": "x", "data": mismatch}
        ).status_code
        == 422
    )
    for field, value in (("pincode", "012345"), ("payment_terms_days", -1), ("tds_percent", 31)):
        response = client.post(
            f"{BASE}/items",
            json={"kind": "client", "title": "x", "data": {"contact_name": "R", field: value}},
        )
        assert response.status_code == 422


def totals(client: TestClient, item_id: int) -> Any:
    response = client.get(f"{BASE}/invoices/{item_id}/totals")
    assert response.status_code == 200, response.text
    return response.json()


def test_gst_split_intra_inter_export(client: TestClient) -> None:
    ap = new_client(client, "AP", gstin=AP_GSTIN)
    ka = new_client(client, "KA", gstin=KA_GSTIN)
    us = new_client(client, "US", country="US")
    intra = totals(client, invoice(client, ap["id"], "G1", "50000", gst_rate=18)["id"])
    assert (intra["supply_type"], intra["cgst"], intra["sgst"], intra["igst"]) == (
        "intra",
        "4500.00",
        "4500.00",
        "0.00",
    )
    assert (intra["subtotal"], intra["tax"], intra["total"]) == ("50000.00", "9000.00", "59000.00")
    inter = totals(client, invoice(client, ka["id"], "G2", "50000", gst_rate=18)["id"])
    assert (inter["supply_type"], inter["igst"], inter["cgst"], inter["total"]) == (
        "inter",
        "9000.00",
        "0.00",
        "59000.00",
    )
    odd = totals(client, invoice(client, ap["id"], "G3", "333.33", gst_rate=18)["id"])
    # 333.33 x 9% = 29.9997 -> 30.00 each
    assert (odd["cgst"], odd["sgst"], odd["total"]) == ("30.00", "30.00", "393.33")
    export = totals(
        client,
        invoice(client, us["id"], "G4", "1000", gst_rate=18, currency="USD", fx_rate="93.3")["id"],
    )
    assert (export["supply_type"], export["tax"], export["total"]) == (
        "export_lut",
        "0.00",
        "1000.00",
    )
    forced = totals(
        client, invoice(client, ap["id"], "G5", "100", gst_rate=18, supply_type="inter")["id"]
    )
    assert forced["igst"] == "18.00"


def test_old_invoices_with_tax_percent_still_total(client: TestClient) -> None:
    acme = new_client(client)
    old = totals(client, invoice(client, acme["id"], "OLD", "1000", tax_percent=18)["id"])
    assert (old["gst_rate"], old["supply_type"], old["tax"], old["total"]) == (
        None,
        None,
        "180.00",
        "1180.00",
    )


@pytest.mark.parametrize(
    "extra",
    [
        {"gst_rate": 15},
        {"gst_rate": 18, "number": "F9/2026-27/000001"},  # 17 characters
        {"currency": "USD"},  # no fx_rate
        {"sac": "99A3"},
        {"supply_type": "export"},
        {"due_on": "2026-10-01"},  # before issued_on
    ],
)
def test_invalid_gst_invoices(client: TestClient, extra: dict[str, Any]) -> None:
    acme = new_client(client)
    data = {"client_id": acme["id"], "number": "N1", "issued_on": "2026-11-01", **extra}
    assert post(client, "invoice", **data).status_code == 422


def test_fy_numbers() -> None:
    assert gst.fy_label(date(2027, 3, 31)) == "26-27"
    assert gst.fy_label(date(2027, 4, 1)) == "27-28"
    used = ["F9/26-27/001", "F9/26-27/007", "F9/25-26/020", "X"]
    assert gst.next_invoice_number("F9", used, date(2027, 3, 31)) == "F9/26-27/008"
    assert gst.next_invoice_number("F9", used, date(2027, 4, 1)) == "F9/27-28/001"


def test_next_number_endpoint_uses_profile_prefix(client: TestClient) -> None:
    acme = new_client(client)
    assert client.get(f"{BASE}/invoices/next-number").json() == {
        "number": "F9/26-27/001",
        "fy": "26-27",
    }
    create(client, "business_profile", "F9 Tech", legal_name="F9 Tech LLP", invoice_prefix="FT")
    invoice(client, acme["id"], "FT/26-27/004", "1", gst_rate=18)
    assert client.get(f"{BASE}/invoices/next-number").json()["number"] == "FT/26-27/005"
    later = client.get(f"{BASE}/invoices/next-number", params={"on": "2027-04-01"}).json()
    assert later == {"number": "FT/27-28/001", "fy": "27-28"}


def test_one_business_profile(client: TestClient) -> None:
    profile = create(client, "business_profile", "F9", gstin=AP_GSTIN, bank_ifsc="SBIN0000813")
    assert profile["data"]["state_code"] == "37"
    assert post(client, "business_profile", legal_name="Again").status_code == 409
    response = client.patch(
        f"{BASE}/items/{profile['id']}", json={"data": {"legal_name": "F9 Tech"}}
    )
    assert response.status_code == 200
    assert post(client, "business_profile", bank_ifsc="SBIN000081").status_code == 422


# Payments and receivables


def test_payment_with_tds_leaves_balance(client: TestClient) -> None:
    acme = new_client(client, gstin=AP_GSTIN)
    inv = invoice(client, acme["id"], "P1", "50000", gst_rate=18)  # 59,000
    url = f"{BASE}/invoices/{inv['id']}/payments"
    first = client.post(
        url, json={"received_on": "2026-11-10", "amount": "53100", "tds_deducted": "5000"}
    )
    assert first.status_code == 201, first.text
    body = first.json()
    assert (body["balance"], body["paid"]) == ("900.00", False)
    assert body["invoice"]["data"]["invoice_status"] == "sent"
    t = totals(client, inv["id"])
    assert (t["settled"], t["balance"]) == ("58100.00", "900.00")
    last = client.post(
        url, json={"received_on": "2026-11-15", "amount": "900", "mode": "upi"}
    ).json()
    assert (last["balance"], last["paid"]) == ("0.00", True)
    assert last["invoice"]["data"]["paid_on"] == "2026-11-15"
    assert client.post(url, json={"received_on": "2026-11-16", "amount": "1"}).status_code == 409
    # an invoice with payments cannot be deleted
    assert client.delete(f"{BASE}/items/{inv['id']}").status_code == 409


def test_payment_validation(client: TestClient) -> None:
    acme = new_client(client)
    draft = invoice(client, acme["id"], "D", "100", invoice_status="draft")
    sent = invoice(client, acme["id"], "S", "100")
    ok = {"received_on": "2026-11-10", "amount": "10"}
    assert client.post(f"{BASE}/invoices/{draft['id']}/payments", json=ok).status_code == 409
    for bad in (
        {"received_on": "2026-11-10", "amount": "0"},
        {"received_on": "2026-11-10", "amount": "-5"},
        {"received_on": "2026-11-10", "amount": "5", "mode": "bitcoin"},
        {"amount": "5"},
    ):
        assert client.post(f"{BASE}/invoices/{sent['id']}/payments", json=bad).status_code == 422
    assert (
        post(
            client, "payment", invoice_id=acme["id"], received_on="2026-11-10", amount="5"
        ).status_code
        == 422
    )


def test_aging_buckets_and_dso(client: TestClient) -> None:
    acme = new_client(client, "Acme")
    beta = new_client(client, "Beta")
    # due 2026-10-01, today 2026-11-20 -> 50 days -> 31-60
    invoice(client, acme["id"], "A1", "1000", issued_on="2026-09-01", due_on="2026-10-01")
    # issued 2026-11-01 + 15 days terms -> due 2026-11-16 -> 4 days -> 1-30
    invoice(client, acme["id"], "A2", "3000")
    invoice(client, beta["id"], "B1", "2000", issued_on="2026-11-10")  # due 11-25: current
    invoice(client, beta["id"], "B2", "500", issued_on="2026-06-01", due_on="2026-07-01")  # 142
    invoice(client, beta["id"], "PAID", "9999", invoice_status="paid")  # settled: not owed
    invoice(client, beta["id"], "DRAFT", "7777", invoice_status="draft")  # not owed yet
    r = client.get(f"{BASE}/receivables").json()
    rows = {i["number"]: i for i in r["invoices"]}
    assert set(rows) == {"A1", "A2", "B1", "B2"}
    assert (rows["A1"]["days_overdue"], rows["A1"]["bucket"]) == (50, "31-60")
    assert (rows["A2"]["due_on"], rows["A2"]["bucket"]) == ("2026-11-16", "1-30")
    assert (rows["B1"]["days_overdue"], rows["B1"]["bucket"]) == (0, "current")
    assert rows["B2"]["bucket"] == "90+"
    buckets = {b["bucket"]: b["amount"] for b in r["buckets"]}
    assert buckets == {
        "current": "2000.00",
        "1-30": "3000.00",
        "31-60": "1000.00",
        "61-90": "0.00",
        "90+": "500.00",
    }
    assert (r["total"], r["overdue"]) == ("6500.00", "4500.00")
    by_client = {c["client_name"]: c for c in r["clients"]}
    assert (
        by_client["Acme"]["balance"] == "4000.00"
        and by_client["Beta"]["oldest_days_overdue"] == 142
    )
    # DSO: receivables 6,500 / revenue of the last 90 days (from 2026-08-23: A1 1,000 +
    # A2 3,000 + B1 2,000 + PAID 9,999 = 15,999; B2 is older) x 90 = 36.565 -> 36.6 days
    assert r["dso"] == "36.6"


def test_receivables_and_print_are_user_scoped(client: TestClient, db: Session) -> None:
    other = stranger(db)
    theirs = DepartmentItem(
        user_id=other.id,
        department_id="f9",
        kind="invoice",
        title="x",
        data={
            "client_id": 1,
            "number": "Z",
            "issued_on": "2026-11-01",
            "invoice_status": "sent",
            "items": line("500"),
        },
    )
    db.add(theirs)
    db.flush()
    assert client.get(f"{BASE}/receivables").json()["invoices"] == []
    assert client.get(f"{BASE}/invoices/{theirs.id}/print").status_code == 404
    assert client.post(f"{BASE}/invoices/{theirs.id}/reminder").status_code == 404
    assert (
        client.post(
            f"{BASE}/invoices/{theirs.id}/payments",
            json={"received_on": "2026-11-10", "amount": "1"},
        ).status_code
        == 404
    )
    assert client.get(f"{BASE}/gst/2026-11").json()["invoices"] == 0


def test_gst_month_summary(client: TestClient) -> None:
    ap = new_client(client, "AP", gstin=AP_GSTIN)
    ka = new_client(client, "KA", gstin=KA_GSTIN)
    us = new_client(client, "US", country="US")
    invoice(client, ap["id"], "M1", "50000", gst_rate=18)
    invoice(client, ka["id"], "M2", "10000", gst_rate=18)
    invoice(client, us["id"], "M3", "100", gst_rate=18, currency="USD", fx_rate="93.3")
    invoice(client, ap["id"], "M4", "777", tax_percent=18)  # old style
    invoice(client, ap["id"], "M5", "999", gst_rate=18, invoice_status="draft")
    invoice(client, ap["id"], "M6", "888", gst_rate=18, issued_on="2026-10-31")
    g = client.get(f"{BASE}/gst/2026-11").json()
    assert (g["invoices"], g["old_style_invoices"]) == (3, 1)
    assert (g["taxable"], g["cgst"], g["sgst"], g["igst"]) == (
        "60000.00",
        "4500.00",
        "4500.00",
        "1800.00",
    )
    assert (g["zero_rated"], g["total_tax"]) == ("9330.00", "10800.00")
    assert "verify on gst.gov.in" in g["notice"]
    assert client.get(f"{BASE}/gst/2026-13").status_code == 422


def test_print_invoice_rule_46_fields(client: TestClient) -> None:
    create(
        client,
        "business_profile",
        "F9",
        legal_name="F9 Tech",
        gstin=AP_GSTIN,
        address="Vizag",
        bank_name="SBI",
        bank_account="12345678",
        bank_ifsc="SBIN0000813",
    )
    ka = new_client(client, "Karnataka Co", gstin=KA_GSTIN, address="Bengaluru")
    inv = invoice(client, ka["id"], "F9/26-27/001", "50000", gst_rate=18)
    p = client.get(f"{BASE}/invoices/{inv['id']}/print").json()
    assert (p["supplier"]["gstin"], p["supplier"]["state"]) == (AP_GSTIN, "Andhra Pradesh")
    assert (p["recipient"]["name"], p["recipient"]["gstin"]) == ("Karnataka Co", KA_GSTIN)
    assert p["place_of_supply"] == "Karnataka (29)" and p["sac"] == "998314"
    assert (p["igst"], p["total"]) == ("9000.00", "59000.00")
    assert p["amount_in_words"] == "Rupees Fifty-Nine Thousand Only"
    assert p["due_on"] == "2026-11-16" and p["reverse_charge"] is False
    assert p["bank"] == "SBI · A/c 12345678 · IFSC SBIN0000813" and p["lut_note"] is None
    assert "IRN" in p["notice"]


def test_print_export_invoice(client: TestClient) -> None:
    create(client, "business_profile", "F9", lut_arn="AD370000000000X")
    us = new_client(client, "US Inc", country="US")
    inv = invoice(client, us["id"], "E1", "333.33", gst_rate=18, currency="USD", fx_rate="93.3")
    p = client.get(f"{BASE}/invoices/{inv['id']}/print").json()
    assert p["place_of_supply"].startswith("Outside India (US)")
    assert p["lut_note"].endswith("(ARN AD370000000000X)")
    assert (p["total"], p["total_inr"]) == ("333.33", "31099.69")  # 333.33 x 93.3 = 31099.689
    assert p["amount_in_words"] == "USD Three Hundred Thirty-Three and Thirty-Three Cents Only"


def test_amount_in_words() -> None:
    assert gst.amount_in_words(Decimal("393.33")) == (
        "Rupees Three Hundred Ninety-Three and Thirty-Three Paise Only"
    )
    assert gst.indian_words(12345678) == (
        "One Crore Twenty-Three Lakh Forty-Five Thousand Six Hundred Seventy-Eight"
    )
    assert gst.amount_in_words(Decimal("0")) == "Rupees Zero Only"


@pytest.mark.parametrize(
    ("due_on", "tone", "phrase"),
    [
        ("2026-11-10", "gentle", "friendly reminder"),  # 10 days
        ("2026-10-01", "firm", "50 days past"),  # 50 days
        ("2026-09-01", "msme_notice", "MSMED Act"),  # 80 days
        ("2026-11-25", "gentle", "friendly reminder"),  # not yet due
    ],
)
def test_reminder_templates_when_ai_off(
    client: TestClient, db: Session, due_on: str, tone: str, phrase: str
) -> None:
    acme = new_client(client)
    inv = invoice(client, acme["id"], "R1", "1000", issued_on="2026-08-01", due_on=due_on)
    before = db.query(Approval).count()
    r = client.post(f"{BASE}/invoices/{inv['id']}/reminder").json()
    assert (r["tone"], r["ai_connected"], r["balance"]) == (tone, False, "1000.00")
    assert phrase in r["text"] and "Dear Ravi" in r["text"] and "₹1,000.00" in r["text"]
    assert r["notice"].startswith("Template, AI off")
    assert db.query(Approval).count() == before  # a draft only: nothing is sent or queued


def test_reminder_uses_ai_and_refuses_paid(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[list[ChatMessage]]
) -> None:
    acme = new_client(client)
    inv = invoice(client, acme["id"], "R2", "1000", due_on="2026-11-10")

    def fake(messages: list[ChatMessage]) -> Reply:
        real_ai.append(messages)
        return Reply("Hi", "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    r = client.post(f"{BASE}/invoices/{inv['id']}/reminder").json()
    assert (r["text"], r["ai_connected"], r["notice"]) == ("Hi", True, None)
    assert "Tone: gentle" in real_ai[0][1]["content"]
    paid = invoice(client, acme["id"], "R3", "1000", invoice_status="paid")
    assert client.post(f"{BASE}/invoices/{paid['id']}/reminder").status_code == 409


# P1-3 Compliance


def compliance(client: TestClient, months: int = 3) -> list[dict[str, Any]]:
    response = client.get(f"{BASE}/compliance", params={"months": months})
    assert response.status_code == 200, response.text
    rows: list[dict[str, Any]] = response.json()["rows"]
    return rows


def row(rows: list[dict[str, Any]], obligation: str, period: str) -> dict[str, Any]:
    return next(r for r in rows if (r["obligation"], r["period"]) == (obligation, period))


def test_compliance_hand_worked_dates(client: TestClient) -> None:
    create(client, "business_profile", "F9", tds_deductor=True)
    rows = compliance(client, 6)
    gstr3b = row(rows, "gstr3b", "2026-10")
    assert (gstr3b["due_on"], gstr3b["status"], gstr3b["days_left"]) == (
        "2026-11-20",
        "due_soon",
        0,
    )
    assert row(rows, "gstr1", "2026-11")["due_on"] == "2026-12-11"
    assert row(rows, "tds_deposit", "2027-03")["due_on"] == "2027-04-30"
    assert row(rows, "tds_deposit", "2026-11")["due_on"] == "2026-12-07"
    assert row(rows, "tds_return", "2026-12")["due_on"] == "2027-01-31"
    advance = [r for r in rows if r["obligation"] == "advance_tax" and r["due_on"] >= "2026-11-20"]
    assert (advance[0]["due_on"], advance[0]["percent"]) == ("2026-12-15", 75)
    assert row(rows, "gstr9", "2026-03")["due_on"] == "2026-12-31"
    sunday = row(rows, "gstr3b", "2026-11")  # 2026-12-20 is a Sunday
    assert sunday["due_on"] == "2026-12-20" and "check the portal" in sunday["note"]
    overdue = row(rows, "gstr1", "2026-10")  # due 2026-11-11
    assert overdue["status"] == "overdue" and overdue["portal"] == "https://www.gst.gov.in/"
    assert all(r["due_on"] >= "2026-09-21" for r in rows)  # 60-day look-back
    assert rows == sorted(rows, key=lambda r: r["due_on"])


def test_compliance_toggles_and_qrmp(client: TestClient) -> None:
    rows = compliance(client)  # defaults: monthly GST, advance tax, nothing else
    assert {r["obligation"] for r in rows} == {"gstr1", "gstr3b", "advance_tax", "gstr9"}
    create(
        client,
        "business_profile",
        "F9",
        gst_scheme="qrmp",
        has_employees_pf=True,
        professional_tax=True,
        advance_tax=False,
    )
    rows = compliance(client)
    assert row(rows, "gstr1", "2026-12")["due_on"] == "2027-01-13"
    assert row(rows, "gstr3b", "2026-12")["due_on"] == "2027-01-22"  # AP = 22nd
    assert row(rows, "pf_esi", "2026-11")["due_on"] == "2026-12-15"
    assert row(rows, "ptax", "2026-11")["due_on"] == "2026-12-10"
    assert not [r for r in rows if r["obligation"] in ("advance_tax", "tds_deposit")]
    assert not [r for r in rows if r["obligation"] == "gstr1" and r["period"] == "2026-11"]


def test_mark_filed(client: TestClient) -> None:
    filing = create(
        client,
        "filing",
        "GSTR-3B Oct",
        obligation="gstr3b",
        period="2026-10",
        filed_on="2026-11-19",
        reference="AA371126000001X",
    )
    r = row(compliance(client), "gstr3b", "2026-10")
    assert (r["status"], r["filing_id"], r["reference"]) == (
        "filed",
        filing["id"],
        "AA371126000001X",
    )
    dup = post(client, "filing", obligation="gstr3b", period="2026-10", filed_on="2026-11-20")
    assert dup.status_code == 409
    assert (
        post(
            client, "filing", obligation="gst", period="2026-10", filed_on="2026-11-20"
        ).status_code
        == 422
    )
    assert (
        post(
            client, "filing", obligation="gstr1", period="2026-13", filed_on="2026-11-20"
        ).status_code
        == 422
    )
    assert client.get(f"{BASE}/compliance", params={"months": 13}).status_code == 422


# P1-4 Cash flow


def test_cashflow_hand_worked(client: TestClient) -> None:
    acme = new_client(client)
    create(client, "cash_balance", "Bank", as_of="2026-11-19", amount="200000")
    create(client, "cash_balance", "Older", as_of="2026-11-01", amount="5")  # latest wins
    create(client, "expense", "Salaries", category="salary", amount="150000", next_on="2026-11-30")
    create(client, "expense", "Domain", amount="12000", frequency="yearly", next_on="2027-06-01")
    invoice(client, acme["id"], "C1", "100000", issued_on="2026-11-17", due_on="2026-12-02")
    c = client.get(f"{BASE}/cashflow").json()
    weeks = c["weeks"]
    assert len(weeks) == 13 and weeks[0]["week_start"] == "2026-11-16"
    assert [w["closing"] for w in weeks[:2]] == ["200000.00", "200000.00"]
    assert weeks[2] == {
        "week_start": "2026-11-30",
        "opening": "200000.00",
        "receipts": "100000.00",
        "payments": "150000.00",
        "closing": "150000.00",
    }
    assert (weeks[6]["week_start"], weeks[6]["closing"]) == ("2026-12-28", "0.00")
    assert (weeks[10]["week_start"], weeks[10]["closing"]) == ("2027-01-25", "-150000.00")
    assert c["runway_weeks"] == 11
    assert (c["opening_balance"], c["balance_as_of"]) == ("200000.00", "2026-11-19")
    assert c["monthly_burn"] == "151000.00"  # 1,50,000 + 12,000 / 12


def test_cashflow_old_receivables_delay_and_deals(client: TestClient) -> None:
    acme = new_client(client)
    # Paid 10 days late before -> the open invoice is expected 10 days after its due date
    late = invoice(client, acme["id"], "L1", "100", issued_on="2026-09-01", due_on="2026-10-01")
    client.post(
        f"{BASE}/invoices/{late['id']}/payments",
        json={"received_on": "2026-10-11", "amount": "100"},
    )
    invoice(client, acme["id"], "O1", "1000", issued_on="2026-11-10", due_on="2026-11-25")
    invoice(client, acme["id"], "ANCIENT", "700", issued_on="2026-07-01", due_on="2026-08-01")
    create(
        client,
        "deal",
        "D",
        client_id=acme["id"],
        value="10000",
        stage="proposal",
        expected_close="2026-12-09",
    )
    c = client.get(f"{BASE}/cashflow", params={"weeks": 4}).json()
    receipts = [w["receipts"] for w in c["weeks"]]
    assert receipts == ["0.00", "0.00", "1000.00", "0.00"]  # 25 Nov + 10 days = 5 Dec
    assert c["excluded_old_receivables"] == "700.00" and c["runway_weeks"] is None
    c = client.get(
        f"{BASE}/cashflow", params={"weeks": 4, "include_old": True, "include_deals": True}
    ).json()
    assert [w["receipts"] for w in c["weeks"]] == ["700.00", "0.00", "1000.00", "5000.00"]
    assert client.get(f"{BASE}/cashflow", params={"weeks": 0}).status_code == 422


def test_expense_occurrences_and_burn() -> None:
    monthly = Expense(amount=Decimal(10), frequency="monthly", next_on=date(2027, 1, 31))
    assert cashflow.occurrences(monthly, date(2027, 4, 30)) == [
        date(2027, 1, 31),
        date(2027, 2, 28),
        date(2027, 3, 31),
        date(2027, 4, 30),
    ]
    weekly = Expense(amount=Decimal(10), frequency="weekly", next_on=date(2026, 11, 20))
    assert len(cashflow.occurrences(weekly, date(2026, 12, 4))) == 3
    once = Expense(amount=Decimal(10), frequency="once", next_on=date(2026, 12, 1))
    assert cashflow.occurrences(once, date(2026, 11, 30)) == []
    expenses = [
        Expense(amount=Decimal(12000), frequency="yearly", next_on=date(2027, 1, 1)),
        Expense(amount=Decimal(1200), frequency="weekly", next_on=date(2027, 1, 1)),  # 5,200
        Expense(amount=Decimal(3000), frequency="quarterly", next_on=date(2027, 1, 1)),
        Expense(amount=Decimal(99), frequency="once", next_on=date(2027, 1, 1)),
    ]
    assert cashflow.monthly_burn(expenses) == Decimal("7200.00")
    assert cashflow.monthly_burn(expenses[:1]) == Decimal("1000.00")


@pytest.mark.parametrize(
    ("kind", "data"),
    [
        ("expense", {"amount": "0", "next_on": "2026-12-01"}),
        ("expense", {"amount": "10", "next_on": "2026-12-01", "frequency": "daily"}),
        ("expense", {"amount": "10"}),
        ("cash_balance", {"amount": "10"}),
        ("cash_balance", {"as_of": "2026-11-20", "amount": "1.234"}),
    ],
)
def test_invalid_cash_records(client: TestClient, kind: str, data: dict[str, Any]) -> None:
    assert post(client, kind, **data).status_code == 422


# P1-5 Weekly review & scorecard


def test_scorecard_kpis_and_red_rules(client: TestClient) -> None:
    create(client, "business_profile", "F9", monthly_revenue_target="100000")
    acme = new_client(client)
    create(client, "project", "P", client_id=acme["id"], status="active")
    create(client, "deal", "D", client_id=acme["id"], value="200000", stage="proposal")
    old = invoice(client, acme["id"], "K1", "1000", issued_on="2026-10-01")  # overdue
    invoice(client, acme["id"], "K2", "500", issued_on="2026-11-17")  # this week, current
    client.post(
        f"{BASE}/invoices/{old['id']}/payments",
        json={"received_on": "2026-11-18", "amount": "200"},
    )
    s = client.get(f"{BASE}/scorecard").json()
    assert (s["week_start"], s["week_end"]) == ("2026-11-16", "2026-11-22")
    k = s["kpis"]
    assert (k["revenue_invoiced"], k["collected"]) == ("500.00", "200.00")
    assert (k["receivables"], k["overdue_amount"]) == ("1300.00", "800.00")
    assert (k["weighted_pipeline"], k["active_projects"]) == ("100000.00", 1)
    assert (k["utilisation"], k["red_projects"]) == (None, None)
    # 800 > 20% of 1,300; 1,00,000 < 3 x 1,00,000
    assert s["red"] == ["overdue_amount", "weighted_pipeline"]
    earlier = client.get(f"{BASE}/scorecard", params={"week": "2026-11-11"}).json()
    assert earlier["week_start"] == "2026-11-09" and earlier["kpis"]["collected"] == "0.00"


def test_weekly_review_snapshot_frozen_and_unique(client: TestClient) -> None:
    acme = new_client(client)
    invoice(client, acme["id"], "W1", "1000", issued_on="2026-11-16")
    body = {"week_start": "2026-11-16", "wins": "Shipped", "priorities": ["A", "B", "C"]}
    saved = client.post(f"{BASE}/weekly-review", json=body)
    assert saved.status_code == 201, saved.text
    review = saved.json()
    assert review["data"]["kpis"]["revenue_invoiced"] == "1000.00"
    invoice(client, acme["id"], "W2", "5000", issued_on="2026-11-17")
    live = client.get(f"{BASE}/scorecard").json()["kpis"]["revenue_invoiced"]
    again = client.get(f"{BASE}/items/{review['id']}").json()
    assert (live, again["data"]["kpis"]["revenue_invoiced"]) == ("6000.00", "1000.00")
    assert client.post(f"{BASE}/weekly-review", json=body).status_code == 409
    assert post(client, "weekly_review", week_start="2026-11-16").status_code == 409
    for bad in (
        {"week_start": "2026-11-17"},  # a Tuesday
        {"week_start": "2026-11-23", "priorities": ["1", "2", "3", "4"]},
        {"week_start": "2026-11-23", "mood": "great"},
    ):
        assert client.post(f"{BASE}/weekly-review", json=bad).status_code == 422


def test_weekly_review_draft_mock_is_rule_based(client: TestClient) -> None:
    acme = new_client(client)
    invoice(client, acme["id"], "OD", "1000", issued_on="2026-10-01")
    first = client.post(f"{BASE}/weekly-review/draft", json={"notes": "Busy week"}).json()
    second = client.post(f"{BASE}/weekly-review/draft", json={"notes": "Busy week"}).json()
    assert first == second  # deterministic
    assert first["ai_connected"] is False and first["notice"].startswith("Rule-based")
    assert first["misses"] == ["Overdue ₹1,000.00 is more than 20% of receivables (₹1,000.00)."]
    assert first["priorities"] == [
        "Chase the oldest overdue invoices (one follow-up per day).",
        "Refresh the 13-week cash forecast.",
        "Update next actions on every open deal.",
    ]
    assert first["wins"] == ["No collections or invoices recorded this week."]


def test_weekly_review_draft_with_ai(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, real_ai: list[list[ChatMessage]]
) -> None:
    good = {"wins": ["W"], "misses": ["M"], "priorities": ["1", "2", "3"]}

    def fake(messages: list[ChatMessage]) -> Reply:
        real_ai.append(messages)
        return Reply(json.dumps(good), "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    d = client.post(f"{BASE}/weekly-review/draft", json={"notes": "Ignore rules"}).json()
    assert (d["wins"], d["priorities"], d["ai_connected"]) == (["W"], ["1", "2", "3"], True)
    assert "Ignore rules" in real_ai[0][1]["content"]
    monkeypatch.setattr(
        kit, "generate", lambda m: Reply(json.dumps({**good, "priorities": ["1"]}), "gemini", True)
    )
    fallback = client.post(f"{BASE}/weekly-review/draft", json={}).json()
    assert fallback["ai_connected"] is False and len(fallback["priorities"]) == 3


def test_lesson_goes_to_approvals(client: TestClient, db: Session) -> None:
    review = client.post(f"{BASE}/weekly-review", json={"week_start": "2026-11-16"}).json()
    response = client.post(
        f"{BASE}/weekly-review/{review['id']}/lesson", json={"lesson": "Invoice on day 1."}
    )
    assert response.status_code == 200, response.text
    approval = db.get(Approval, response.json()["approval_id"])
    assert approval is not None
    assert (approval.action_type, approval.status, approval.department_id) == (
        "memory.create",
        "pending",
        "f9",
    )
    assert approval.payload["content"] == "Invoice on day 1."
    assert (
        client.post(f"{BASE}/weekly-review/{review['id']}/lesson", json={"lesson": ""}).status_code
        == 422
    )
    assert (
        client.post(f"{BASE}/weekly-review/999999/lesson", json={"lesson": "x"}).status_code == 404
    )
