from datetime import date, timedelta

from app.db import get_db


def create_loan(client, quantity="2"):
    with client.application.app_context():
        tool_id = get_db().execute("SELECT id FROM tools ORDER BY id LIMIT 1").fetchone()[0]
    response = client.post("/loans", data={
        "borrower_name": "Rani Peminjam",
        "tool_id": str(tool_id),
        "quantity": quantity,
        "due_at": (date.today() + timedelta(days=2)).isoformat(),
    })
    assert response.status_code == 303
    with client.application.app_context():
        loan = get_db().execute("SELECT id, tool_id FROM loans ORDER BY id DESC LIMIT 1").fetchone()
    return dict(loan)


def available_stock(app, tool_id):
    with app.app_context():
        return get_db().execute(
            """SELECT t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END), 0)
               FROM tools t LEFT JOIN loans l ON l.tool_id=t.id WHERE t.id=? GROUP BY t.id""",
            (tool_id,),
        ).fetchone()[0]


def test_return_marks_loan_complete_and_restores_stock(client, app):
    loan = create_loan(client)
    assert available_stock(app, loan["tool_id"]) == 2

    response = client.post(f"/loans/{loan['id']}/return", data={}, follow_redirects=True)

    assert response.status_code == 200
    assert "Pengembalian berhasil dicatat".encode() in response.data
    assert b"Rani Peminjam" in response.data
    assert b"Dikembalikan" in response.data
    assert available_stock(app, loan["tool_id"]) == 4
    with app.app_context():
        row = get_db().execute("SELECT status, returned_at FROM loans WHERE id=?", (loan["id"],)).fetchone()
    assert row["status"] == "returned"
    assert row["returned_at"] == date.today().isoformat()


def test_completed_loan_cannot_be_returned_twice(client):
    loan = create_loan(client, quantity="1")
    assert client.post(f"/loans/{loan['id']}/return", data={}).status_code == 303
    assert client.post(f"/loans/{loan['id']}/return", data={}).status_code == 404


def test_legacy_returns_url_redirects_to_combined_transaction_screen(client):
    response = client.get("/returns")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/loans#active-loans")
