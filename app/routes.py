"""Core lending screens and deployment observability endpoints."""

import json
import logging
import sqlite3
import time
import uuid
from datetime import date, datetime, timezone

from flask import Blueprint, current_app, flash, g, jsonify, redirect, render_template, request, url_for

from .catalog import TOOL_DESCRIPTIONS, TOOL_IMAGES
from .db import get_db
from .security import csrf_token

bp = Blueprint("main", __name__)
logger = logging.getLogger("equipment_lending")


@bp.app_context_processor
def inject_template_state():
    db = get_db()
    system_online = db.execute("SELECT 1").fetchone() is not None
    return {
        "today": date.today().isoformat(),
        "csrf_token": csrf_token,
        "fault_active": current_app.extensions.get("fault_active", False),
        "system_online": system_online,
        "tool_images": TOOL_IMAGES,
        "tool_descriptions": TOOL_DESCRIPTIONS,
    }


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
        "spans": [
            {"span_id": f"{g.request_id}-{i + 1}", "parent_id": g.request_id, **span}
            for i, span in enumerate(getattr(g, "db_spans", []))
        ],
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
    query = """SELECT l.*, t.name AS tool_name, t.category AS tool_category
               FROM loans l JOIN tools t ON t.id=l.tool_id"""
    params = []
    if status:
        query += " WHERE l.status=?"
        params.append(status)
    query += " ORDER BY l.id DESC"
    return get_db().execute(query, params).fetchall()


@bp.get("/dashboard")
@bp.get("/")
def dashboard():
    all_tools = _tools()
    db = get_db()
    active_count = db.execute("SELECT COUNT(*) FROM loans WHERE status='active'").fetchone()[0]
    returned_count = db.execute("SELECT COUNT(*) FROM loans WHERE status='returned'").fetchone()[0]
    total_units = sum(tool["total_quantity"] for tool in all_tools)
    available_units = sum(tool["available"] for tool in all_tools)
    return render_template(
        "dashboard.html",
        total_types=len(all_tools),
        total_units=total_units,
        available_units=available_units,
        borrowed_units=total_units - available_units,
        active_count=active_count,
        returned_count=returned_count,
        active_loans=_loans("active")[:5],
        recent_transactions=_loans()[:6],
    )


@bp.get("/catalog")
def inventory():
    all_tools = _tools()
    category = request.args.get("category", "").strip()
    query = request.args.get("q", "").strip()
    availability = request.args.get("availability", "").strip()
    if availability not in {"available", "limited", "unavailable"}:
        availability = ""
    categories = sorted({tool["category"] for tool in all_tools})
    folded_query = query.casefold()

    def matches_availability(tool):
        if availability == "available":
            return tool["available"] > 0 and tool["available"] / max(tool["total_quantity"], 1) > 0.25
        if availability == "limited":
            return tool["available"] > 0 and tool["available"] / max(tool["total_quantity"], 1) <= 0.25
        if availability == "unavailable":
            return tool["available"] <= 0
        return True

    matching_tools = [
        tool for tool in all_tools
        if (not category or tool["category"] == category)
        and (not folded_query or folded_query in tool["name"].casefold())
        and matches_availability(tool)
    ]
    per_page = 6
    total_pages = max(1, (len(matching_tools) + per_page - 1) // per_page)
    page = min(max(request.args.get("page", 1, type=int) or 1, 1), total_pages)
    start = (page - 1) * per_page
    total_units = sum(tool["total_quantity"] for tool in all_tools)
    available_units = sum(tool["available"] for tool in all_tools)
    return render_template(
        "inventory.html",
        tools=matching_tools[start:start + per_page],
        categories=categories,
        selected_category=category,
        selected_availability=availability,
        search_query=query,
        tool_count=len(all_tools),
        total_units=total_units,
        available_count=available_units,
        borrowed_count=total_units - available_units,
        result_count=len(matching_tools),
        page=page,
        total_pages=total_pages,
        page_numbers=range(max(1, page - 2), min(total_pages, page + 2) + 1),
        page_start=start + 1 if matching_tools else 0,
        page_end=min(start + per_page, len(matching_tools)),
    )


def _render_loans(error=None, form_data=None, created=False, status=200):
    return render_template(
        "loans.html",
        tools=_tools(),
        active_loans=_loans("active"),
        history_loans=_loans("returned"),
        error=error,
        form_data=form_data or {},
        created=created,
    ), status


@bp.get("/loans")
def loans_page():
    return _render_loans(
        form_data={"tool_id": request.args.get("tool_id", "")},
        created=request.args.get("created") == "1",
    )[0]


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
        due = None
        error = "Tanggal kembali tidak valid."
    if not 2 <= len(borrower) <= 80:
        error = "Nama peminjam harus berisi 2–80 karakter."
    if not tool_id or not quantity or quantity < 1:
        error = "Pilih alat dan jumlah minimal 1."
    if error:
        return _render_loans(error, request.form, status=400)

    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        tool = db.execute(
            """SELECT t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END), 0) AS available
               FROM tools t LEFT JOIN loans l ON l.tool_id=t.id WHERE t.id=? GROUP BY t.id""",
            (tool_id,),
        ).fetchone()
        if tool is None:
            db.rollback()
            return _render_loans("Alat tidak ditemukan.", request.form, status=400)
        if quantity > tool["available"]:
            db.rollback()
            return _render_loans("Jumlah melebihi stok yang tersedia.", request.form, status=400)
        db.execute(
            "INSERT INTO loans (tool_id, borrower_name, quantity, borrowed_at, due_at, status) VALUES (?, ?, ?, ?, ?, 'active')",
            (tool_id, borrower, quantity, date.today().isoformat(), due.isoformat()),
        )
        db.commit()
    except sqlite3.Error as exc:
        db.rollback()
        logger.error(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(),
            "service": "equipment-lending",
            "request_id": g.request_id,
            "event": "loan_create_failed",
            "error": str(exc),
        }))
        return _render_loans("Peminjaman gagal diproses.", request.form, status=500)
    flash("Peminjaman berhasil dicatat. Ketersediaan alat sudah diperbarui.", "success")
    return redirect(url_for("main.loans_page", created="1"), code=303)


@bp.post("/loans/<int:loan_id>/return")
def return_loan(loan_id):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    result = db.execute(
        "UPDATE loans SET status='returned', returned_at=? WHERE id=? AND status='active'",
        (date.today().isoformat(), loan_id),
    )
    if result.rowcount != 1:
        db.rollback()
        return jsonify(error="Pinjaman tidak ditemukan atau sudah dikembalikan"), 404
    db.commit()
    flash("Pengembalian berhasil dicatat. Alat kini tersedia kembali di katalog.", "success")
    return redirect(url_for("main.loans_page") + "#active-loans", code=303)


@bp.get("/returns")
def returns_page():
    return redirect(url_for("main.loans_page") + "#active-loans", code=302)


@bp.get("/health")
def health():
    return jsonify(status="ok")


@bp.get("/ready")
def ready():
    try:
        get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ready", database="ok")
    except Exception:
        logger.error(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(),
            "service": "equipment-lending",
            "request_id": g.request_id,
            "event": "readiness_check_failed",
        }))
        return jsonify(status="not_ready", database="error"), 503


@bp.get("/version")
def version():
    return jsonify(
        version=current_app.config["APP_VERSION"],
        commit=current_app.config["APP_COMMIT"],
        environment=current_app.config["APP_ENV"],
    )


@bp.get("/metrics")
def metrics():
    return jsonify(current_app.extensions["metrics"].snapshot())


@bp.post("/ops/smoke")
def smoke_transaction():
    """Run a loan/return round trip without leaving demo data behind."""
    if current_app.config["FAULT_INJECTION_ENABLED"] and current_app.extensions.get("fault_active"):
        return jsonify(error="Fault injection aktif di staging", request_id=g.request_id), 503
    db = get_db()
    try:
        db.execute("BEGIN IMMEDIATE")
        tool = db.execute(
            """SELECT t.id, t.total_quantity - COALESCE(SUM(CASE WHEN l.status='active' THEN l.quantity ELSE 0 END),0) AS available
               FROM tools t LEFT JOIN loans l ON l.tool_id=t.id GROUP BY t.id ORDER BY t.id LIMIT 1"""
        ).fetchone()
        if tool is None or tool["available"] < 1:
            db.rollback()
            return jsonify(status="failed", reason="No available seeded tool"), 503
        cursor = db.execute(
            "INSERT INTO loans (tool_id, borrower_name, quantity, borrowed_at, due_at, status) VALUES (?, ?, 1, ?, ?, 'active')",
            (tool["id"], "SMOKE-PROBE", date.today().isoformat(), date.today().isoformat()),
        )
        loan_id = cursor.lastrowid
        db.execute(
            "UPDATE loans SET status='returned', returned_at=? WHERE id=?",
            (date.today().isoformat(), loan_id),
        )
        db.execute("DELETE FROM loans WHERE id=?", (loan_id,))
        db.commit()
        return jsonify(status="ok", transaction="loan-return-roundtrip", persisted_demo_data=False)
    except sqlite3.Error:
        db.rollback()
        logger.error(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(),
            "service": "equipment-lending",
            "request_id": g.request_id,
            "event": "smoke_transaction_failed",
        }))
        return jsonify(status="failed", request_id=g.request_id), 500


@bp.post("/ops/fault")
def toggle_fault():
    if not current_app.config["FAULT_INJECTION_ENABLED"]:
        return jsonify(error="Fault injection tidak diaktifkan"), 404
    current_app.extensions["fault_active"] = request.form.get("active") == "true"
    return redirect(url_for("main.dashboard"), code=303)


@bp.app_errorhandler(404)
def not_found(_error):
    if request.path.startswith(("/health", "/ready", "/version", "/metrics", "/loans/", "/ops/")):
        return jsonify(error="Not found", request_id=getattr(g, "request_id", "unknown")), 404
    return "Halaman tidak ditemukan", 404
