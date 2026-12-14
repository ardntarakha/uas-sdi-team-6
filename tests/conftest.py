import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "APP_ENV": "test",
        "APP_VERSION": "test-version",
        "APP_COMMIT": "test-commit",
        "FAULT_INJECTION_ENABLED": True,
    })
    yield app


@pytest.fixture
def client(app):
    return app.test_client()
