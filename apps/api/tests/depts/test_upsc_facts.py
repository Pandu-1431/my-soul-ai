"""Fact and data bank (UPSC P2): source rule, change maths, refresh with a fake network."""

from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.depts.upsc import clock, facts

BASE = "/api/d/upsc"
F = f"{BASE}/facts"
NOW = datetime(2026, 12, 2, 6, 30, tzinfo=UTC)


def fact(**changes: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "indicator": "Test index",
        "value": 100,
        "unit": "index",
        "period": "2024",
        "geo": "India",
        "source": "Typed from a textbook table",
    }
    return {**data, **changes}


def add(client: TestClient, **changes: Any) -> Any:
    data = fact(**changes)
    return client.post(
        f"{BASE}/items", json={"kind": "fact", "title": data["indicator"], "data": data}
    )


class Network:
    """Simulated World Bank: one payload per indicator code."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail: set[str] = set()
        self.payloads: dict[str, Any] = {}

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.calls.append(str(request.url))
        code = request.url.path.rsplit("/", 1)[-1]
        if code in self.fail:
            return httpx.Response(500)
        meta = {"page": 1}
        rows = self.payloads.get(code, [{"date": "2024", "value": 5.0}])
        return httpx.Response(200, json=[meta, rows])


@pytest.fixture
def net(monkeypatch: pytest.MonkeyPatch) -> Network:
    network = Network()
    monkeypatch.setattr(clock, "now", lambda: NOW)
    monkeypatch.setattr(
        facts, "http_client", lambda: httpx.Client(transport=httpx.MockTransport(network.handler))
    )
    return network


# Change maths


def test_change_formula_matches_hand_worked_values() -> None:
    assert facts.change(100, 105) == (5, 5.0)
    assert facts.change(200, 150) == (-50, -25.0)
    assert facts.change(8, 7) == (-1, -12.5)
    assert facts.change(0, 3) == (3, None)  # no percentage from a zero base


def test_series_is_ordered_oldest_first_and_first_point_has_no_change() -> None:
    points = facts.build_series([("2024", 105.0), ("2022", 100.0), ("2023", 110.0)])
    assert [(p.period, p.delta, p.pct) for p in points] == [
        ("2022", None, None),
        ("2023", 10.0, 10.0),
        ("2024", -5.0, -4.5455),
    ]


def test_changes_endpoint_groups_by_indicator_and_geography(client: TestClient) -> None:
    for period, value in (("2023", 200), ("2024", 150)):
        assert add(client, period=period, value=value).status_code == 201
    assert add(client, period="2024", value=9, geo="World").status_code == 201
    result = client.get(f"{F}/changes", params={"indicator": "test INDEX", "geo": "india"}).json()
    assert len(result) == 1
    assert result[0]["points"][1] == {
        "period": "2024",
        "value": 150.0,
        "delta": -50.0,
        "pct": -25.0,
    }
    assert result[0]["verified"] is False
    assert len(client.get(f"{F}/changes").json()) == 2


# Source and verified rules


def test_a_fact_must_name_its_source(client: TestClient) -> None:
    assert add(client, source="").status_code == 422
    assert add(client, source="   ").status_code == 422


def test_verified_needs_a_source_url(client: TestClient) -> None:
    assert add(client, verified=True).status_code == 422
    assert add(client, verified=True, source_url="not a url").status_code == 422
    ok = add(client, verified=True, source_url="https://example.org/table")
    assert ok.status_code == 201 and ok.json()["data"]["verified"] is True


def test_unknown_fields_and_bad_period_are_rejected(client: TestClient) -> None:
    assert add(client, mood="good").status_code == 422
    assert add(client, period="last year").status_code == 422
    assert add(client, value="lots").status_code == 422


def test_nothing_is_seeded(client: TestClient) -> None:
    assert client.get(f"{BASE}/items", params={"kind": "fact"}).json() == []
    assert client.get(f"{F}/changes").json() == []


# CRUD


def test_facts_can_be_updated_and_deleted(client: TestClient) -> None:
    item_id = add(client).json()["id"]
    patched = client.patch(f"{BASE}/items/{item_id}", json={"data": fact(value=101.5)})
    assert patched.status_code == 200 and patched.json()["data"]["value"] == 101.5
    assert client.delete(f"{BASE}/items/{item_id}").status_code in (200, 204)
    assert client.get(f"{BASE}/items/{item_id}").status_code == 404


# Refresh


def test_refresh_stores_verified_facts_with_source_and_date(
    client: TestClient, net: Network
) -> None:
    net.payloads["NY.GDP.MKTP.KD.ZG"] = [
        {"date": "2024", "value": 6.5},
        {"date": "2023", "value": 8.0},
        {"date": "2022", "value": None},
    ]
    result = client.post(f"{F}/refresh").json()
    assert result["created"] == 2 + 1 + 1 and result["errors"] == []
    rows = client.get(f"{BASE}/items", params={"kind": "fact"}).json()
    gdp = [r["data"] for r in rows if r["data"]["indicator"].startswith("GDP")]
    assert {g["period"] for g in gdp} == {"2023", "2024"}  # the null year is skipped
    assert all(g["verified"] and g["retrieved_on"] == "2026-12-02" for g in gdp)
    assert all(g["source"] == facts.WORLD_BANK_SOURCE and g["geo"] == "India" for g in gdp)
    assert all("api.worldbank.org" in g["source_url"] for g in gdp)
    assert len(net.calls) == 3 and all("format=json" in c for c in net.calls)


def test_refresh_runs_once_a_day(client: TestClient, net: Network) -> None:
    client.post(f"{F}/refresh")
    again = client.post(f"{F}/refresh").json()
    assert again["created"] == 0 and len(again["already_today"]) == 3
    assert len(net.calls) == 3  # no second network round


def test_refresh_does_not_duplicate_periods_on_a_later_day(
    client: TestClient, net: Network, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post(f"{F}/refresh")
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 3, 6, 30, tzinfo=UTC))
    net.payloads["NY.GDP.MKTP.KD.ZG"] = [
        {"date": "2024", "value": 5.0},
        {"date": "2025", "value": 6},
    ]
    result = client.post(f"{F}/refresh").json()
    assert result["created"] == 1 and result["skipped"] == 3
    assert len(client.get(f"{BASE}/items", params={"kind": "fact"}).json()) == 4


def test_one_failing_indicator_does_not_block_the_rest(client: TestClient, net: Network) -> None:
    net.fail.add("FP.CPI.TOTL.ZG")
    result = client.post(f"{F}/refresh").json()
    assert result["created"] == 2 and len(result["errors"]) == 1
    assert "Inflation" in result["errors"][0]


def test_bad_payload_is_reported_not_stored(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(clock, "now", lambda: NOW)
    transport = httpx.MockTransport(lambda r: httpx.Response(200, json={"message": "nope"}))
    monkeypatch.setattr(facts, "http_client", lambda: httpx.Client(transport=transport))
    result = client.post(f"{F}/refresh").json()
    assert result["created"] == 0 and len(result["errors"]) == 3


def test_facts_endpoints_need_login(anon_client: TestClient) -> None:
    assert anon_client.get(f"{F}/changes").status_code == 401
    assert anon_client.post(f"{F}/refresh").status_code == 401
