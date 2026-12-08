
import pytest
import app as app_module
from database import db, init_db


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Use a separate temporary database for every test
    test_db = tmp_path / "test_marketmate.db"
    monkeypatch.setattr(db, "path", str(test_db))

    with app_module.app.app_context():
        init_db()

    app_module.app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key"
    )

    with app_module.app.test_client() as client:
        yield client


def register_user(client):
    return client.post("/register", data={
        "owner_name": "Test User",
        "email": "test@example.com",
        "password": "testpass123",
        "business_name": "Test Cafe",
        "category": "Restaurant / Cafe",
        "location": "Bidar",
        "description": "Test business"
    })


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"MarketMate" in response.data


def test_user_registration(client):
    response = register_user(client)

    assert response.status_code == 302
    assert response.location.endswith("/dashboard")

    user = db.one(
        "SELECT * FROM users WHERE email=?",
        ("test@example.com",)
    )
    assert user is not None


def test_short_password_rejected(client):
    response = client.post("/register", data={
        "owner_name": "Test User",
        "email": "short@example.com",
        "password": "123",
        "business_name": "Test Cafe"
    })

    assert response.status_code == 200

    user = db.one(
        "SELECT * FROM users WHERE email=?",
        ("short@example.com",)
    )
    assert user is None


def test_login_with_valid_credentials(client):
    register_user(client)
    client.get("/logout")

    response = client.post("/login", data={
        "email": "test@example.com",
        "password": "testpass123"
    })

    assert response.status_code == 302
    assert response.location.endswith("/dashboard")


def test_login_with_invalid_password(client):
    register_user(client)
    client.get("/logout")

    response = client.post("/login", data={
        "email": "test@example.com",
        "password": "wrongpassword"
    })

    assert response.status_code == 200
    assert b"incorrect" in response.data.lower()


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/login" in response.location


def test_products_page_and_add_product(client):
    register_user(client)

    response = client.get("/products")
    assert response.status_code == 200

    response = client.post("/products", data={
        "name": "Cold Coffee",
        "category": "Beverages",
        "description": "Fresh cold coffee",
        "price": "120",
        "cost": "60"
    })

    assert response.status_code == 302

    product = db.one(
        "SELECT * FROM products WHERE name=?",
        ("Cold Coffee",)
    )
    assert product is not None
    assert product["price"] == 120


def test_content_studio_generation(client, monkeypatch):
    register_user(client)

    # Mock AI generation to avoid real API calls during testing
    monkeypatch.setattr(
        app_module,
        "generate_ai",
        lambda kind, payload: ("Test generated marketing content", "Demo")
    )

    response = client.post("/content", data={
        "product": "Cold Coffee",
        "description": "Fresh coffee",
        "price": "120",
        "audience": "Students",
        "platform": "Instagram",
        "language": "English",
        "objective": "Increase sales",
        "tone": "Friendly",
        "format": "Social media caption"
    })

    assert response.status_code == 200
    assert b"Test generated marketing content" in response.data

    saved_content = db.one(
        "SELECT * FROM generated_content WHERE output_text=?",
        ("Test generated marketing content",)
    )
    assert saved_content is not None
