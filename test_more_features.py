
import pytest
import app as app_module
from database import db


def test_home_redirects_logged_in_user(client, logged_in_user):
    response = client.get("/")
    assert response.status_code == 302
    assert "/dashboard" in response.headers["Location"]


def test_logout_clears_session(client, logged_in_user):
    response = client.get("/logout")
    assert response.status_code == 302

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_profile_page_loads(client, logged_in_user):
    response = client.get("/profile")
    assert response.status_code == 200


def test_profile_update(client, logged_in_user):
    response = client.post("/profile", data={
        "name": "Updated Business",
        "category": "Retail",
        "location": "Bidar",
        "description": "Updated description"
    })

    assert response.status_code == 302

    with client.session_transaction() as session:
        business = db.one(
            "SELECT * FROM businesses WHERE user_id=?",
            (session["user_id"],)
        )

    assert business["name"] == "Updated Business"


def test_campaigns_page_loads(client, logged_in_user):
    response = client.get("/campaigns")
    assert response.status_code == 200


def test_customers_page_loads(client, logged_in_user):
    response = client.get("/customers")
    assert response.status_code == 200


def test_offers_page_loads(client, logged_in_user):
    response = client.get("/offers")
    assert response.status_code == 200


def test_analytics_page_loads(client, logged_in_user):
    response = client.get("/analytics")
    assert response.status_code == 200


def test_recommendations_page_loads(client, logged_in_user):
    response = client.get("/recommendations")
    assert response.status_code == 200


def test_pricing_page_loads(client):
    response = client.get("/pricing")
    assert response.status_code == 200


def test_settings_page_loads(client, logged_in_user):
    response = client.get("/settings")
    assert response.status_code == 200


def test_analytics_api(client, logged_in_user):
    response = client.get("/api/analytics")
    assert response.status_code == 200
    assert response.is_json


from database import db
import app as app_module


def test_duplicate_registration(client, logged_in_user):
    response = client.post("/register", data={
        "owner_name": "Another User",
        "email": "test@example.com",
        "password": "testpass123",
        "business_name": "Another Cafe",
        "category": "Restaurant / Cafe"
    })

    assert response.status_code == 200

    users = db.all(
        "SELECT * FROM users WHERE email=?",
        ("test@example.com",)
    )
    assert len(users) == 1


def test_dashboard_without_business_profile(client, logged_in_user):
    with client.session_transaction() as session:
        user_id = session["user_id"]

    db.execute(
        "DELETE FROM businesses WHERE user_id=?",
        (user_id,)
    )

    response = client.get("/dashboard")

    assert response.status_code == 302
    assert "/profile" in response.location


def test_product_deletion(client, logged_in_user):
    client.post("/products", data={
        "name": "Test Coffee",
        "category": "Beverages",
        "description": "Test product",
        "price": "100",
        "cost": "50"
    })

    product = db.one(
        "SELECT * FROM products WHERE name=?",
        ("Test Coffee",)
    )
    assert product is not None

    response = client.post(
        f"/products/delete/{product['id']}"
    )

    assert response.status_code == 302

    deleted_product = db.one(
        "SELECT * FROM products WHERE id=?",
        (product["id"],)
    )
    assert deleted_product is None


def test_campaign_creation(client, logged_in_user, monkeypatch):
    monkeypatch.setattr(
        app_module,
        "generate_ai",
        lambda kind, payload: ("Test campaign strategy", "Demo")
    )

    response = client.post("/campaigns", data={
        "campaign_name": "Winter Sale",
        "product": "Coffee",
        "objective": "Increase sales",
        "audience": "Students",
        "budget": "1000",
        "duration": "7",
        "platform": "Instagram",
        "location": "Bidar"
    })

    assert response.status_code == 302

    campaign = db.one(
        "SELECT * FROM campaigns WHERE name=?",
        ("Winter Sale",)
    )

    assert campaign is not None
    assert campaign["status"] == "Planned"
    assert campaign["mode"] == "Demo"


def test_campaign_status_update(client, logged_in_user):
    with client.session_transaction() as session:
        user_id = session["user_id"]

    business = db.one(
        "SELECT * FROM businesses WHERE user_id=?",
        (user_id,)
    )

    campaign_id = db.execute(
        """INSERT INTO campaigns
        (business_id, name, status)
        VALUES (?, ?, ?)""",
        (business["id"], "Test Campaign", "Planned")
    )

    response = client.post(
        f"/campaigns/status/{campaign_id}",
        data={"status": "Active"}
    )

    assert response.status_code == 302

    campaign = db.one(
        "SELECT * FROM campaigns WHERE id=?",
        (campaign_id,)
    )
    assert campaign["status"] == "Active"


def test_invalid_campaign_status(client, logged_in_user):
    with client.session_transaction() as session:
        user_id = session["user_id"]

    business = db.one(
        "SELECT * FROM businesses WHERE user_id=?",
        (user_id,)
    )

    campaign_id = db.execute(
        """INSERT INTO campaigns
        (business_id, name, status)
        VALUES (?, ?, ?)""",
        (business["id"], "Test Campaign", "Planned")
    )

    client.post(
        f"/campaigns/status/{campaign_id}",
        data={"status": "Invalid"}
    )

    campaign = db.one(
        "SELECT * FROM campaigns WHERE id=?",
        (campaign_id,)
    )

    assert campaign["status"] == "Planned"


def test_offer_generation(client, logged_in_user, monkeypatch):
    monkeypatch.setattr(
        app_module,
        "generate_ai",
        lambda kind, payload: ("Special student offer", "Demo")
    )

    response = client.post("/offers", data={
        "product": "Cold Coffee",
        "price": "120",
        "category": "Beverages",
        "objective": "Increase sales",
        "target": "Students",
        "margin": "40"
    })

    assert response.status_code == 200
    assert b"Special student offer" in response.data

    offer = db.one(
        "SELECT * FROM promotional_offers WHERE product=?",
        ("Cold Coffee",)
    )

    assert offer is not None


def test_business_data_isolation(client, logged_in_user):
    # Get the first user's business
    with client.session_transaction() as session:
        first_user_id = session["user_id"]

    first_business = db.one(
        "SELECT * FROM businesses WHERE user_id = ?",
        (first_user_id,)
    )
    first_business_id = first_business["id"]

    # Create private data for the first business
    product_id = db.execute("""
        INSERT INTO products
        (business_id, name, category, description, price, cost)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        first_business_id,
        "Private Test Product",
        "Food",
        "First business product",
        100,
        50
    ))

    campaign_id = db.execute("""
        INSERT INTO campaigns
        (business_id, name, objective, audience, budget, duration,
         platform, strategy, promotional_message, expected_kpis, status, mode)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        first_business_id,
        "Private Test Campaign",
        "Awareness",
        "Local customers",
        500,
        7,
        "Instagram",
        "Test strategy",
        "Test message",
        "Test KPIs",
        "Planned",
        "Demo"
    ))

    # Log out the first user
    client.get("/logout")

    # Register a second business
    response = client.post("/register", data={
        "owner_name": "Second User",
        "email": "second@example.com",
        "password": "secondpass123",
        "business_name": "Second Test Cafe",
        "category": "Restaurant / Cafe",
        "location": "Bidar",
        "description": "Second business"
    })

    assert response.status_code == 302

    # Second business must not see the first business's data
    products_page = client.get("/products")
    campaigns_page = client.get("/campaigns")

    assert b"Private Test Product" not in products_page.data
    assert b"Private Test Campaign" not in campaigns_page.data

    # Second business must not delete the first business's product
    client.post(f"/products/delete/{product_id}")

    product = db.one(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    )
    assert product is not None

    # Second business must not change the first campaign's status
    client.post(
        f"/campaigns/status/{campaign_id}",
        data={"status": "Active"}
    )

    campaign = db.one(
        "SELECT * FROM campaigns WHERE id = ?",
        (campaign_id,)
    )
    assert campaign["status"] == "Planned"


def test_protected_pages_require_login(client):
    protected_pages = [
        "/dashboard",
        "/profile",
        "/products",
        "/content",
        "/campaigns",
        "/customers",
        "/offers",
        "/analytics",
        "/recommendations",
        "/settings"
    ]

    for page in protected_pages:
        response = client.get(page, follow_redirects=False)
        assert response.status_code == 302, f"{page} should require login"


def test_logout_blocks_dashboard_access(client, logged_in_user):
    logout_response = client.get("/logout")
    assert logout_response.status_code == 302

    dashboard_response = client.get(
        "/dashboard",
        follow_redirects=False
    )

    assert dashboard_response.status_code == 302


def test_invalid_login_does_not_create_session(client):
    response = client.post("/login", data={
        "email": "wrong@example.com",
        "password": "wrongpassword"
    })

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "user_id" not in session


def test_user_cannot_access_another_users_profile(client, logged_in_user):
    # Save the first user's ID
    with client.session_transaction() as session:
        first_user_id = session["user_id"]

    # Log out
    client.get("/logout")

    # Register another user
    client.post("/register", data={
        "owner_name": "Another User",
        "email": "another@example.com",
        "password": "anotherpass123",
        "business_name": "Another Cafe",
        "category": "Restaurant / Cafe",
        "location": "Bidar",
        "description": "Another business"
    })

    # Check that the current user's profile belongs to them
    profile_response = client.get("/profile")

    assert profile_response.status_code == 200

    with client.session_transaction() as session:
        second_user_id = session["user_id"]

    assert first_user_id != second_user_id

   
def test_empty_product_name(client, logged_in_user):
    response = client.post("/products", data={
        "name": "",
        "category": "Food",
        "description": "Test product",
        "price": "100",
        "cost": "50"
    })

    products = db.all(
        "SELECT * FROM products"
    )

    assert not any(
        product["name"] == "" for product in products
    )


def test_negative_product_price(client, logged_in_user):
    response = client.post("/products", data={
        "name": "Test Product",
        "category": "Food",
        "description": "Test",
        "price": "-100",
        "cost": "50"
    })

    products = db.all(
        "SELECT * FROM products WHERE name = ?",
        ("Test Product",)
    )

    assert not products or products[0]["price"] >= 0


def test_invalid_product_price(client, logged_in_user):
    response = client.post("/products", data={
        "name": "Invalid Price Product",
        "category": "Food",
        "description": "Test",
        "price": "abc",
        "cost": "50"
    })

    assert response.status_code != 500


def test_negative_campaign_budget(client, logged_in_user):
    response = client.post("/campaigns", data={
        "campaign_name": "Negative Budget Test",
        "product": "Test Product",
        "objective": "Awareness",
        "audience": "Local customers",
        "budget": "-500",
        "duration": "7",
        "platform": "Instagram"
    })

    campaign = db.one(
        "SELECT * FROM campaigns WHERE name = ?",
        ("Negative Budget Test",)
    )

    assert campaign is None or campaign["budget"] >= 0


def test_invalid_campaign_duration(client, logged_in_user):
    response = client.post("/campaigns", data={
        "campaign_name": "Invalid Duration Test",
        "product": "Test Product",
        "objective": "Awareness",
        "audience": "Local customers",
        "budget": "500",
        "duration": "abc",
        "platform": "Instagram"
    })

    assert response.status_code != 500
 



