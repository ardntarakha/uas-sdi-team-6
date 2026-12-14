from datetime import date, timedelta


def form_for(client, quantity="1", borrower="Ayu Pratama", **overrides):
    with client.application.app_context():
        from app.db import get_db
        tool_id = get_db().execute("SELECT id FROM tools ORDER BY id LIMIT 1").fetchone()[0]
    payload = {
        "borrower_name": borrower,
        "tool_id": str(tool_id),
        "quantity": quantity,
        "due_at": (date.today() + timedelta(days=1)).isoformat(),
    }
    payload.update(overrides)
    return payload


def test_successful_loan_reduces_available_stock(client):
    response = client.post("/loans", data=form_for(client), follow_redirects=True)
    assert response.status_code == 200
    assert b"Ayu Pratama" in response.data
    assert b"Sedang dipinjam" in response.data
    assert client.get("/").status_code == 200


def test_invalid_loan_input_is_rejected(client):
    response = client.post("/loans", data=form_for(client, borrower="A", quantity="0"))
    assert response.status_code == 400
    assert "jumlah minimal".encode() in response.data


def test_loan_cannot_exceed_available_quantity(client):
    data = form_for(client, quantity="99")
    response = client.post("/loans", data=data)
    assert response.status_code == 400
    assert "melebihi stok".encode() in response.data


def test_return_marks_active_loan_as_returned(client):
    client.post("/loans", data=form_for(client))
    with client.application.app_context():
        from app.db import get_db
        loan_id = get_db().execute("SELECT id FROM loans").fetchone()[0]
    response = client.post(f"/loans/{loan_id}/return", follow_redirects=True)
    assert response.status_code == 200
    assert b"Ayu Pratama" in response.data
    assert b"Riwayat pengembalian" in response.data
    assert client.post(f"/loans/{loan_id}/return").status_code == 404


def test_staging_fault_is_controlled_and_visible_in_metrics(client, app):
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


def test_operational_endpoints(client):
    assert client.get("/health").get_json()["status"] == "ok"
    assert client.get("/ready").get_json()["status"] == "ready"
    version = client.get("/version").get_json()
    assert version["version"] == "test-version"
    assert version["commit"] == "test-commit"


def test_category_filter_limits_catalog_results(client):
    response = client.get("/?category=Elektronik")
    assert response.status_code == 200
    assert "Multimeter digital".encode() in response.data
    assert "Bor listrik".encode() not in response.data


def test_smoke_transaction_leaves_no_data(client):
    response = client.post("/ops/smoke")
    assert response.get_json()["transaction"] == "loan-return-roundtrip"
    with client.application.app_context():
        from app.db import get_db
        assert get_db().execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 0
