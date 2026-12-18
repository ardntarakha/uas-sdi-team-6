from datetime import date, timedelta

from app.db import get_db


def form_for(client, quantity="1", borrower="Ayu Pratama", **overrides):
    with client.application.app_context():
        tool_id = get_db().execute("SELECT id FROM tools ORDER BY id LIMIT 1").fetchone()[0]
    payload = {
        "borrower_name": borrower,
        "tool_id": str(tool_id),
        "quantity": quantity,
        "due_at": (date.today() + timedelta(days=1)).isoformat(),
    }
    payload.update(overrides)
    return payload


def tool_stock(app, tool_id):
    with app.app_context():
        return get_db().execute(
            """SELECT t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END), 0)
               FROM tools t LEFT JOIN loans l ON l.tool_id=t.id WHERE t.id=? GROUP BY t.id""",
            (tool_id,),
        ).fetchone()[0]


def test_successful_loan_reduces_available_stock_and_is_listed(client, app):
    payload = form_for(client, quantity="2")
    tool_id = int(payload["tool_id"])
    response = client.post("/loans", data=payload, follow_redirects=True)

    assert response.status_code == 200
    assert "Peminjaman berhasil dicatat".encode() in response.data
    assert b"Ayu Pratama" in response.data
    assert b"Gitar Akustik" in response.data
    assert tool_stock(app, tool_id) == 2
    with app.app_context():
        loan = get_db().execute("SELECT status, quantity FROM loans").fetchone()
        assert tuple(loan) == ("active", 2)


def test_invalid_loan_input_is_rejected(client):
    response = client.post("/loans", data=form_for(client, borrower="A", quantity="0"))
    assert response.status_code == 400
    assert "jumlah minimal".encode() in response.data


def test_loan_cannot_exceed_available_quantity(client):
    response = client.post("/loans", data=form_for(client, quantity="99"))
    assert response.status_code == 400
    assert "melebihi stok".encode() in response.data


def test_loan_post_requires_csrf_token(anon_client):
    response = anon_client.post("/loans", data=form_for(anon_client))
    assert response.status_code == 400


def test_operational_endpoints_are_public(anon_client):
    assert anon_client.get("/health").get_json()["status"] == "ok"
    assert anon_client.get("/ready").get_json()["status"] == "ready"
    version = anon_client.get("/version").get_json()
    assert version["version"] == "test-version"
    assert version["commit"] == "test-commit"
    metrics = anon_client.get("/metrics").get_json()
    assert "p95_ms" in metrics
    assert "success_rate_percent" in metrics


def test_login_and_registration_screens_are_removed(anon_client):
    assert anon_client.get("/login").status_code == 404
    assert anon_client.get("/register").status_code == 404


def test_staging_fault_is_controlled_and_visible_in_metrics(client):
    for _ in range(10):
        assert client.get("/health").status_code == 200
    client.post("/ops/fault", data={"active": "true"})
    response = client.post("/loans", data=form_for(client))
    assert response.status_code == 503
    assert response.headers.get("X-Request-ID")
    metrics = client.get("/metrics").get_json()
    assert metrics["error_requests"] == 1
    assert metrics["alert"] == "error rate above 5%"
    client.post("/ops/fault", data={"active": "false"})


def test_smoke_transaction_leaves_no_loan_data(client, app):
    response = client.post("/ops/smoke")
    assert response.get_json()["transaction"] == "loan-return-roundtrip"
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 0
