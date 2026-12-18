"""Minimal CSRF protection for the public demo's state-changing forms."""

import hmac
import secrets

from flask import abort, request, session


def csrf_token():
    token = session.get("_csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf_token():
    if request.method != "POST" or request.endpoint == "main.smoke_transaction":
        return
    expected = session.get("_csrf_token", "")
    submitted = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
    if not expected or not hmac.compare_digest(expected, submitted):
        abort(400, description="Token keamanan form tidak valid. Muat ulang halaman lalu coba lagi.")
