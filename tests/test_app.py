from pathlib import Path

import yaml


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_list_orders(client):
    r = client.post("/orders", json={"item": "widget", "quantity": 2})
    assert r.status_code == 201
    orders = client.get("/orders").json()
    assert orders[0]["item"] == "widget"


def test_rejects_bad_order(client):
    assert client.post("/orders", json={"item": "", "quantity": 0}).status_code == 422


def test_metrics_are_exposed(client):
    client.get("/health")
    body = client.get("/metrics").text
    assert "orders_http_requests_total" in body
    assert 'route="/health"' in body


def test_db_fault_makes_health_fail(client):
    client.post("/admin/fault", json={"db_down": True})
    assert client.get("/health").status_code == 503
    assert client.post("/orders", json={"item": "x", "quantity": 1}).status_code == 503
    client.post("/admin/fault", json={})
    assert client.get("/health").status_code == 200


def test_error_fault_returns_500(client):
    client.post("/admin/fault", json={"error_rate": 1.0})
    assert client.get("/orders").status_code == 500
    assert 'status="500"' in client.get("/metrics").text


def test_alert_rules_are_valid_yaml():
    rules = yaml.safe_load(Path("monitoring/alerts.yml").read_text())
    names = {r["alert"] for g in rules["groups"] for r in g["rules"]}
    assert {"OrdersApiDown", "OrdersApiHighErrorRate", "OrdersApiHighLatency"} <= names
    for g in rules["groups"]:
        for r in g["rules"]:
            assert "runbook" in r["annotations"], r["alert"]
