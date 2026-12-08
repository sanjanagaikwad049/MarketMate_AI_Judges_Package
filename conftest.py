
import pytest
import app as app_module
from database import db, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_marketmate.db"
    monkeypatch.setattr(db, "path", str(test_db))

    with app_module.app.app_context():
        init_db()

    app_module.app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key"
    )

    with app_module.app.test_client() as test_client:
        yield test_client


@pytest.fixture
def logged_in_user(client):
    response = client.post("/register", data={
        "owner_name": "Test User",
        "email": "test@example.com",
        "password": "testpass123",
        "business_name": "Test Cafe",
        "category": "Restaurant / Cafe",
        "location": "Bidar",
        "description": "Test business"
    })

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "user_id" in session

    return response
