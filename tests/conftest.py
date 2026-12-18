import pytest

from app import create_app
from flask.testing import FlaskClient


class CsrfTestClient(FlaskClient):
    def post(self, *args, **kwargs):
        data = kwargs.get("data")
        if isinstance(data, dict) and "csrf_token" not in data:
            with self.session_transaction() as session:
                token = session.get("_csrf_token")
            if token:
                kwargs["data"] = {**data, "csrf_token": token}
        return super().post(*args, **kwargs)


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "APP_ENV": "test",
        "APP_VERSION": "test-version",
        "APP_COMMIT": "test-commit",
        "FAULT_INJECTION_ENABLED": True,
        "SECRET_KEY": "test-session-secret",
    })
    app.test_client_class = CsrfTestClient
    yield app


@pytest.fixture
def client(app):
    client = app.test_client()
    with client.session_transaction() as session:
        session["_csrf_token"] = "test-csrf-token"
    return client


@pytest.fixture
def anon_client(app):
    return app.test_client()
