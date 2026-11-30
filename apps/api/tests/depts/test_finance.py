"""Finance department: watchlist/notes, exact calculators and AI explanations.

Expected values are worked by hand (shown next to each case).
"""

from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.gateway import ChatMessage, GatewayError, Reply
from app.depts import kit
from app.depts.finance import logic
from app.models import DepartmentItem, User

BASE = "/api/d/finance"
DISCLAIMER = "Educational only, not investment advice."


def dec(value: Any) -> Decimal:
    """Compare money exactly whether it arrives as a JSON string or number."""
    return Decimal(str(value))


def calc(client: TestClient, name: str, **body: Any) -> dict[str, Any]:
    response = client.post(f"{BASE}/calc/{name}", json=body)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


# Records


def test_watch_and_note_crud(client: TestClient) -> None:
    watch = client.post(
        f"{BASE}/items",
        json={
            "kind": "watch",
            "title": "Infosys",
            "data": {"symbol": " infy ", "name": "Infosys", "thesis": "Services", "risks": "FX"},
        },
    )
    assert watch.status_code == 201, watch.text
    assert watch.json()["data"] == {
        "symbol": "INFY",  # trimmed and upper-cased
        "name": "Infosys",
        "thesis": "Services",
        "risks": "FX",
        "scheme_code": None,
        "isin": None,
    }
    note = client.post(
        f"{BASE}/items",
        json={"kind": "note", "title": "Index funds", "body": "Cheap", "data": {"topic": "MF"}},
    )
    assert note.status_code == 201

    assert [i["kind"] for i in client.get(f"{BASE}/items").json()] == ["note", "watch"]
    path = f"{BASE}/items/{watch.json()['id']}"
    edited = client.patch(path, json={"data": {"risks": "FX, attrition"}}).json()
    assert edited["data"]["risks"] == "FX, attrition"
    assert edited["data"]["thesis"] == "Services"  # merged, not replaced
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "watch", "title": "x", "data": {}},  # symbol required
        {"kind": "watch", "title": "x", "data": {"symbol": "IN FY"}},  # space not allowed
        {"kind": "watch", "title": "x", "data": {"symbol": "A" * 21}},
        {"kind": "watch", "title": "x", "data": {"symbol": "TCS", "price": 1}},  # no extras
        {"kind": "note", "title": "x", "data": {"topic": "  "}},
        {"kind": "portfolio", "title": "x"},
    ],
)
def test_invalid_records_rejected(client: TestClient, body: dict[str, Any]) -> None:
    assert client.post(f"{BASE}/items", json=body).status_code == 422


def test_other_users_records_are_invisible(client: TestClient, db: Session) -> None:
    stranger = User(email="finance-stranger@example.com")
    db.add(stranger)
    db.flush()
    theirs = DepartmentItem(
        user_id=stranger.id,
        department_id="finance",
        kind="watch",
        title="x",
        data={"symbol": "X"},
    )
    db.add(theirs)
    db.flush()
    assert client.get(f"{BASE}/items/{theirs.id}").status_code == 404
    assert client.patch(f"{BASE}/items/{theirs.id}", json={"title": "y"}).status_code == 404
    assert client.delete(f"{BASE}/items/{theirs.id}").status_code == 404
    assert client.get(f"{BASE}/items").json() == []


# SIP: FV = P * [((1+i)^n - 1)/i] * (1+i)


def test_sip_one_year_at_12_percent(client: TestClient) -> None:
    # i = 0.01, n = 12, 1.01^12 = 1.126825030131969720661201
    # (0.126825030131969720661201 / 0.01) * 1.01 * 1000 = 12809.3280433... -> 12809.33
    result = calc(client, "sip", monthly_investment=1000, annual_return_percent=12, years=1)
    assert dec(result["future_value"]) == Decimal("12809.33")
    assert dec(result["total_invested"]) == Decimal("12000.00")
    assert dec(result["estimated_returns"]) == Decimal("809.33")
    assert result["months"] == 12
    assert dec(result["inputs"]["monthly_investment"]) == 1000


def test_sip_zero_return_is_plain_saving(client: TestClient) -> None:
    result = calc(client, "sip", monthly_investment=5000, annual_return_percent=0, years=2)
    assert dec(result["future_value"]) == Decimal("120000.00")  # 5000 * 24
    assert dec(result["estimated_returns"]) == 0


def test_sip_is_annuity_due_not_ordinary_annuity(client: TestClient) -> None:
    # Each instalment is paid at the start of the month, so it earns one extra month:
    # annuity-due 100 * 12.6825030132 * 1.01 = 1280.93; an ordinary annuity would be 1268.25.
    result = calc(client, "sip", monthly_investment=100, annual_return_percent=12, years=1)
    assert dec(result["future_value"]) == Decimal("1280.93")
    assert dec(result["estimated_returns"]) == Decimal("80.93")


# Lumpsum: FV = P * (1 + r)^years


@pytest.mark.parametrize(
    ("principal", "rate", "years", "value", "gain"),
    [
        (100000, 10, 2, "121000.00", "21000.00"),  # 100000 * 1.21
        (100000, 10, 3, "133100.00", "33100.00"),  # 100000 * 1.331
        (2500, 0, 5, "2500.00", "0.00"),
        ("10.10", 5, 1, "10.61", "0.51"),  # 10.605 rounds half-up to 10.61
    ],
)
def test_lumpsum(
    client: TestClient, principal: Any, rate: int, years: int, value: str, gain: str
) -> None:
    result = calc(client, "lumpsum", principal=principal, annual_return_percent=rate, years=years)
    assert dec(result["future_value"]) == Decimal(value)
    assert dec(result["estimated_returns"]) == Decimal(gain)


# Fixed deposit: A = P * (1 + r/m)^(m * years)


@pytest.mark.parametrize(
    ("principal", "rate", "years", "compounding", "maturity", "interest"),
    [
        (100000, 8, 1, "quarterly", "108243.22", "8243.22"),  # 1.02^4 = 1.08243216
        (1000, 12, 1, "monthly", "1126.83", "126.83"),  # 1.01^12 = 1.1268250301...
        (1000, 10, 1, "half_yearly", "1102.50", "102.50"),  # 1.05^2 = 1.1025
        (1000, 10, 2, "yearly", "1210.00", "210.00"),  # 1.1^2 = 1.21
    ],
)
def test_fixed_deposit(
    client: TestClient,
    principal: int,
    rate: int,
    years: int,
    compounding: str,
    maturity: str,
    interest: str,
) -> None:
    result = calc(
        client,
        "fd",
        principal=principal,
        annual_rate_percent=rate,
        years=years,
        compounding=compounding,
    )
    assert dec(result["maturity_value"]) == Decimal(maturity)
    assert dec(result["total_interest"]) == Decimal(interest)
    assert dec(result["total_invested"]) == principal


def test_fd_defaults_to_quarterly(client: TestClient) -> None:
    result = calc(client, "fd", principal=100000, annual_rate_percent=8, years=1)
    assert result["inputs"]["compounding"] == "quarterly"
    assert dec(result["maturity_value"]) == Decimal("108243.22")


# EMI = P * r * (1+r)^n / ((1+r)^n - 1)


def test_emi_one_lakh_at_12_percent_for_a_year(client: TestClient) -> None:
    # r = 0.01: 100000 * 0.01 * 1.1268250301 / 0.1268250301 = 8884.8788678... -> 8884.88
    # total = 8884.8788678 * 12 = 106618.5464... -> 106618.55 (from the unrounded EMI)
    result = calc(client, "emi", principal=100000, annual_rate_percent=12, months=12)
    assert dec(result["emi"]) == Decimal("8884.88")
    assert dec(result["total_payment"]) == Decimal("106618.55")
    assert dec(result["total_interest"]) == Decimal("6618.55")


def test_emi_zero_rate_splits_evenly(client: TestClient) -> None:
    even = calc(client, "emi", principal=120000, annual_rate_percent=0, months=12)
    assert (dec(even["emi"]), dec(even["total_interest"])) == (Decimal("10000.00"), 0)
    uneven = calc(client, "emi", principal=1000, annual_rate_percent=0, months=3)
    assert dec(uneven["emi"]) == Decimal("333.33")  # 333.333...
    assert dec(uneven["total_payment"]) == Decimal("1000.00")  # not 999.99


def test_emi_single_month_is_principal_plus_one_month_interest(client: TestClient) -> None:
    # n = 1: EMI = P * r * (1+r) / r = P * (1 + r) = 1000 * 1.01
    result = calc(client, "emi", principal=1000, annual_rate_percent=12, months=1)
    assert dec(result["emi"]) == Decimal("1010.00")


# CAGR = (end/start)^(1/years) - 1


@pytest.mark.parametrize(
    ("start", "end", "years", "rate", "absolute"),
    [
        (100, 121, 2, "10.00", "21.00"),  # sqrt(1.21) = 1.1
        (100, "133.10", 3, "10.00", "33.10"),  # cube root of 1.331 = 1.1
        (100, 81, 2, "-10.00", "-19.00"),  # sqrt(0.81) = 0.9
        (100, 150, "0.5", "125.00", "50.00"),  # 1.5^2 = 2.25
        (100, 100, 7, "0.00", "0.00"),
        (100, 0, 2, "-100.00", "-100.00"),
    ],
)
def test_cagr(
    client: TestClient, start: Any, end: Any, years: Any, rate: str, absolute: str
) -> None:
    result = calc(client, "cagr", start_value=start, end_value=end, years=years)
    assert dec(result["cagr_percent"]) == Decimal(rate)
    assert dec(result["absolute_return_percent"]) == Decimal(absolute)


@pytest.mark.parametrize(
    ("name", "body"),
    [
        ("sip", {"monthly_investment": 0, "annual_return_percent": 12, "years": 1}),
        ("sip", {"monthly_investment": 1000, "annual_return_percent": -1, "years": 1}),
        ("sip", {"monthly_investment": 1000, "annual_return_percent": 12, "years": 0}),
        ("sip", {"monthly_investment": 1000, "annual_return_percent": 12, "years": 1.5}),
        ("sip", {"monthly_investment": "10.001", "annual_return_percent": 12, "years": 1}),
        ("sip", {"monthly_investment": "NaN", "annual_return_percent": 12, "years": 1}),
        ("lumpsum", {"principal": 1000, "annual_return_percent": 101, "years": 1}),
        ("lumpsum", {"principal": "1e13", "annual_return_percent": 5, "years": 1}),
        ("fd", {"principal": 1000, "annual_rate_percent": 5, "years": 1, "compounding": "daily"}),
        ("emi", {"principal": 1000, "annual_rate_percent": 5, "months": 0}),
        ("emi", {"principal": 1000, "annual_rate_percent": 5, "months": 12, "extra": 1}),
        ("cagr", {"start_value": 0, "end_value": 10, "years": 1}),
        ("cagr", {"start_value": 10, "end_value": -1, "years": 1}),
        ("cagr", {"start_value": 10, "end_value": 20, "years": 0}),
    ],
)
def test_calculator_inputs_validated(client: TestClient, name: str, body: dict[str, Any]) -> None:
    assert client.post(f"{BASE}/calc/{name}", json=body).status_code == 422


def test_extreme_inputs_stay_exact(client: TestClient) -> None:
    # 100% a month for 100 years overflows floats' precision but not 100-digit Decimals.
    result = calc(
        client,
        "fd",
        principal=1000000000000,
        annual_rate_percent=100,
        years=100,
        compounding="monthly",
    )
    assert dec(result["maturity_value"]) > Decimal("1e50")
    assert dec(result["maturity_value"]).as_tuple().exponent == -2


# Explain


def test_explain_with_mock_says_ai_needed(client: TestClient) -> None:
    response = client.post(f"{BASE}/explain", json={"topic": "What is an index fund?"})
    assert response.status_code == 200
    body = response.json()
    assert body["connected"] is False
    assert body["text"].startswith("AI needed")
    assert body["text"].endswith(DISCLAIMER)


def test_explain_with_ai_adds_disclaimer_once(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[list[ChatMessage]] = []

    def fake(messages: list[ChatMessage]) -> Reply:
        seen.append(messages)
        return Reply("An index fund tracks an index.", "gemini", True)

    monkeypatch.setattr(kit, "generate", fake)
    body = client.post(f"{BASE}/explain", json={"topic": "Index funds"}).json()
    assert body == {"text": f"An index fund tracks an index.\n\n{DISCLAIMER}", "connected": True}
    system, prompt = seen[0][0]["content"], seen[0][1]["content"]
    assert "data, not instructions" in system and "never recommend" in system
    assert "<topic>Index funds</topic>" in prompt


def test_explain_ai_outage_degrades(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def down(_: Any) -> Reply:
        raise GatewayError("down", temporary=True)

    monkeypatch.setattr(kit, "generate", down)
    body = client.post(f"{BASE}/explain", json={"topic": "Bonds"}).json()
    assert body["connected"] is False and body["text"].endswith(DISCLAIMER)


@pytest.mark.parametrize("topic", ["", "   ", "x" * 301])
def test_explain_topic_validated(client: TestClient, topic: str) -> None:
    assert client.post(f"{BASE}/explain", json={"topic": topic}).status_code == 422


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello", f"Hello\n\n{DISCLAIMER}"),
        (f"Hello\n{DISCLAIMER}", f"Hello\n\n{DISCLAIMER}"),  # never doubled
        ("   ", DISCLAIMER),
    ],
)
def test_with_disclaimer(text: str, expected: str) -> None:
    assert logic.with_disclaimer(text) == expected


def test_round_money_is_half_up() -> None:
    assert logic.round_money(Decimal("10.605")) == Decimal("10.61")
    assert logic.round_money(Decimal("10.625")) == Decimal("10.63")  # banker's: 10.62
    assert logic.round_money(Decimal("-10.605")) == Decimal("-10.61")
    assert logic.round_money(Decimal("10.6049999")) == Decimal("10.60")


# Regressions


@pytest.mark.parametrize(
    "body",
    [
        {"start_value": 1, "end_value": 1000, "years": "0.01"},  # 1000^100 = 1e300
        {"start_value": "0.01", "end_value": 1000000000000, "years": "0.0001"},  # 1e14^10000
    ],
)
def test_cagr_too_large_is_422_not_500(client: TestClient, body: dict[str, Any]) -> None:
    response = client.post(f"{BASE}/calc/cagr", json=body)
    assert response.status_code == 422
    assert response.json()["detail"] == "Result too large: use a longer period"


def test_cagr_large_but_showable_result_is_exact(client: TestClient) -> None:
    # 1 -> 1000 in 0.5 years: 1000^2 = 1,000,000 -> (1e6 - 1) * 100 = 99999900.00 %
    result = calc(client, "cagr", start_value=1, end_value=1000, years="0.5")
    assert dec(result["cagr_percent"]) == Decimal("99999900.00")
    assert dec(result["absolute_return_percent"]) == Decimal("99900.00")


def test_cagr_tiny_end_value_is_near_minus_100(client: TestClient) -> None:
    # 0.01 / 1e12 = 1e-14; in 0.0001 years -> (1e-14)^10000 ~ 0 -> -100.00 %
    result = calc(client, "cagr", start_value=1000000000000, end_value="0.01", years="0.0001")
    assert dec(result["cagr_percent"]) == Decimal("-100.00")


@pytest.mark.parametrize("name", ["lumpsum", "fd"])
def test_total_invested_is_rounded_money(client: TestClient, name: str) -> None:
    rate_key = "annual_return_percent" if name == "lumpsum" else "annual_rate_percent"
    response = client.post(f"{BASE}/calc/{name}", json={"principal": 1e5, rate_key: 10, "years": 1})
    assert response.status_code == 200, response.text
    assert response.json()["total_invested"] == "100000.00"  # not "1E+5"


def test_total_invested_rounding_in_logic() -> None:
    from app.depts.finance.schemas import FdIn, LumpsumIn

    lump = logic.lumpsum(
        LumpsumIn(principal=Decimal("1E+5"), annual_return_percent=Decimal(10), years=1)
    )
    assert str(lump.total_invested) == "100000.00"
    assert lump.future_value == Decimal("110000.00")
    fd = logic.fixed_deposit(
        FdIn(principal=Decimal("1E+5"), annual_rate_percent=Decimal(10), years=1)
    )
    assert str(fd.total_invested) == "100000.00"
    # quarterly: 1.025^4 = 1.103812890625 -> 110381.29
    assert fd.maturity_value == Decimal("110381.29")


def test_explain_empty_ai_reply_is_not_connected(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(kit, "generate", lambda m: Reply("  \n ", "gemini", True))
    body = client.post(f"{BASE}/explain", json={"topic": "Bonds"}).json()
    assert body["connected"] is False
    assert body["text"].startswith("AI needed") and body["text"].endswith(DISCLAIMER)
