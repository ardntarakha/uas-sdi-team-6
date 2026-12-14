"""Business routes and operational endpoints."""

import json
import logging
import time
import uuid
from datetime import date, datetime, timezone

from flask import Blueprint, current_app, g, jsonify, make_response, redirect, render_template, request, url_for

from .db import get_db

bp = Blueprint("main", __name__)
logger = logging.getLogger("equipment_lending")


@bp.app_context_processor
def inject_template_state():
    return {"today": date.today().isoformat(), "fault_active": current_app.extensions.get("fault_active", False)}


@bp.before_app_request
def begin_request():
    g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    g.request_started = time.perf_counter()
    g.db_spans = []


@bp.after_app_request
def finish_request(response):
    duration_ms = (time.perf_counter() - getattr(g, "request_started", time.perf_counter())) * 1000
    response.headers["X-Request-ID"] = getattr(g, "request_id", "unknown")
    current_app.extensions["metrics"].record(response.status_code, duration_ms)
    logger.info(json.dumps({
        "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "service": "equipment-lending",
        "request_id": getattr(g, "request_id", "unknown"),
        "route": request.path,
        "status": response.status_code,
        "duration_ms": round(duration_ms, 2),
        "storage_open_ms": round(getattr(g, "db_open_ms", 0), 2),
        "spans": [{"span_id": f"{g.request_id}-{i + 1}", "parent_id": g.request_id, **span} for i, span in enumerate(getattr(g, "db_spans", []))],
    }))
    return response


def _tools():
    return get_db().execute(
        """SELECT t.id, t.name, t.category, t.total_quantity,
                  t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END), 0) AS available
           FROM tools t LEFT JOIN loans l ON l.tool_id=t.id
           GROUP BY t.id ORDER BY t.name"""
    ).fetchall()


def _loans(status=None):
    query = """SELECT l.*, t.name AS tool_name FROM loans l JOIN tools t ON t.id=l.tool_id"""
    params = []
    if status:
        query += " WHERE l.status=?"
        params.append(status)
    query += " ORDER BY l.id DESC"
    return get_db().execute(query, params).fetchall()


@bp.get("/")
def inventory():
    all_tools = _tools()
    category = request.args.get("category", "").strip()
    categories = sorted({tool["category"] for tool in all_tools})
    tools = [tool for tool in all_tools if not category or tool["category"] == category]
    active_count = get_db().execute("SELECT COUNT(*) FROM loans WHERE status='active'").fetchone()[0]
    return render_template("inventory.html", tools=tools, categories=categories, selected_category=category, active_count=active_count)


@bp.get("/loans")
def loans_page():
    return render_template("loans.html", tools=_tools(), loans=_loans("active"), error=None)


@bp.post("/loans")
def create_loan():
    if current_app.config["FAULT_INJECTION_ENABLED"] and current_app.extensions.get("fault_active"):
        return jsonify(error="Fault injection aktif di staging", request_id=g.request_id), 503
    borrower = request.form.get("borrower_name", "").strip()
    tool_id = request.form.get("tool_id", type=int)
    quantity = request.form.get("quantity", type=int)
    due_text = request.form.get("due_at", "")
    error = None
    try:
        due = date.fromisoformat(due_text)
        if due < date.today():
            error = "Tanggal kembali harus hari ini atau setelahnya."
    except ValueError:
        error = "Tanggal kembali tidak valid."
    if len(borrower) < 2 or len(borrower) > 80:
        error = "Nama peminjam harus berisi 2–80 karakter."
    if not tool_id or not quantity or quantity < 1:
        error = "Pilih alat dan jumlah minimal 1."
    if error:
        return render_template("loans.html", tools=_tools(), loans=_loans("active"), error=error), 400

    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """SELECT t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END),0) AS available
               FROM tools t LEFT JOIN loans l ON l.tool_id=t.id WHERE t.id=? GROUP BY t.id""", (tool_id,)
        ).fetchone()
        if row is None:
            db.rollback()
            return render_template("loans.html", tools=_tools(), loans=_loans("active"), error="Alat tidak ditemukan."), 400
        if quantity > row["available"]:
            db.rollback()
            return render_template("loans.html", tools=_tools(), loans=_loans("active"), error="Jumlah melebihi stok yang tersedia."), 400
        db.execute(
            "INSERT INTO loans (tool_id, borrower_name, quantity, borrowed_at, due_at) VALUES (?, ?, ?, ?, ?)",
            (tool_id, borrower, quantity, date.today().isoformat(), due.isoformat()),
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.error(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "service": "equipment-lending", "request_id": g.request_id, "event": "loan_create_failed"}))
        return render_template("loans.html", tools=_tools(), loans=_loans("active"), error="Peminjaman gagal diproses."), 500
    return redirect(url_for("main.loans_page"), code=303)


@bp.get("/returns")
def returns_page():
    return render_template("returns.html", active_loans=_loans("active"), returned_loans=_loans("returned"))


@bp.post("/loans/<int:loan_id>/return")
def return_loan(loan_id):
    db = get_db()
    result = db.execute(
        "UPDATE loans SET status='returned', returned_at=? WHERE id=? AND status='active'",
        (date.today().isoformat(), loan_id),
    )
    db.commit()
    if result.rowcount == 0:
        return jsonify(error="Pinjaman tidak ditemukan atau sudah dikembalikan"), 404
    return redirect(url_for("main.returns_page"), code=303)


@bp.get("/health")
def health():
    return jsonify(status="ok")


@bp.get("/ready")
def ready():
    try:
        get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ready", database="ok")
    except Exception:
        logger.error(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "service": "equipment-lending", "request_id": g.request_id, "event": "readiness_check_failed"}))
        return jsonify(status="not_ready", database="error"), 503


@bp.get("/version")
def version():
    return jsonify(version=current_app.config["APP_VERSION"], commit=current_app.config["APP_COMMIT"], environment=current_app.config["APP_ENV"])


@bp.get("/metrics")
def metrics():
    return jsonify(current_app.extensions["metrics"].snapshot())


@bp.post("/ops/smoke")
def smoke_transaction():
    """Exercise a real loan and return in a transaction, leaving no demo data behind."""
    if current_app.config["FAULT_INJECTION_ENABLED"] and current_app.extensions.get("fault_active"):
        return jsonify(error="Fault injection aktif di staging", request_id=g.request_id), 503
    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            """SELECT t.id, t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END),0) AS available
               FROM tools t LEFT JOIN loans l ON l.tool_id=t.id GROUP BY t.id ORDER BY t.id LIMIT 1"""
        ).fetchone()
        if row is None or row["available"] < 1:
            db.rollback()
            return jsonify(status="failed", reason="No available seeded tool"), 503
        cur = db.execute(
            "INSERT INTO loans (tool_id, borrower_name, quantity, borrowed_at, due_at) VALUES (?, ?, 1, ?, ?)",
            (row["id"], "SMOKE-PROBE", date.today().isoformat(), date.today().isoformat()),
        )
        loan_id = cur.lastrowid
        db.execute("UPDATE loans SET status='returned', returned_at=? WHERE id=?", (date.today().isoformat(), loan_id))
        db.execute("DELETE FROM loans WHERE id=? AND status='returned'", (loan_id,))
        db.commit()
        return jsonify(status="ok", transaction="loan-return-roundtrip", persisted_demo_data=False)
    except Exception:
        db.rollback()
        logger.error(json.dumps({"time": datetime.now(timezone.utc).isoformat(), "service": "equipment-lending", "request_id": g.request_id, "event": "smoke_transaction_failed"}))
        return jsonify(status="failed", request_id=g.request_id), 500


@bp.post("/ops/fault")
def toggle_fault():
    if not current_app.config["FAULT_INJECTION_ENABLED"]:
        return jsonify(error="Fault injection tidak diaktifkan"), 404
    current_app.extensions["fault_active"] = request.form.get("active") == "true"
    return redirect(request.referrer or url_for("main.inventory"), code=303)


@bp.app_errorhandler(404)
def not_found(_error):
    if request.path.startswith(("/health", "/ready", "/version", "/metrics", "/loans/")):
        return jsonify(error="Not found", request_id=getattr(g, "request_id", "unknown")), 404
    return make_response("Halaman tidak ditemukan", 404)
