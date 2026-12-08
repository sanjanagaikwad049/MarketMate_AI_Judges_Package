import math
import json
import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from database import db, init_db
from services import generate_ai, analytics_summary, build_recommendations

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-secret")
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

with app.app_context():
    init_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def current_business():
    return db.one("SELECT * FROM businesses WHERE user_id=?", (session["user_id"],))

def owned_business_id():
    business = current_business()
    return business["id"] if business else None

@app.context_processor
def inject_globals():
    return {"business": current_business() if session.get("user_id") else None,
            "demo_mode": not bool(os.getenv("GEMINI_API_KEY"))}

@app.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("owner_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        business_name = request.form.get("business_name", "").strip()
        category = request.form.get("category", "Other")
        if not all([name, email, password, business_name]) or len(password) < 8:
            flash("Complete all required fields. Password must contain at least 8 characters.", "danger")
            return render_template("register.html")
        try:
            db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                       (name, email, generate_password_hash(password)))
            user = db.one("SELECT id FROM users WHERE email=?", (email,))
            db.execute("""INSERT INTO businesses(user_id,name,category,location,description)
                          VALUES(?,?,?,?,?)""",
                       (user["id"], business_name, category, request.form.get("location","").strip(),
                        request.form.get("description","").strip()))
            session["user_id"] = user["id"]
            session["owner_name"] = name
            flash("Your MarketMate account is ready.", "success")
            return redirect(url_for("dashboard"))
        except Exception:
            flash("That email may already be registered. Try logging in.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db.one("SELECT * FROM users WHERE email=?", (request.form.get("email","").lower().strip(),))
        if user and check_password_hash(user["password_hash"], request.form.get("password","")):
            session["user_id"] = user["id"]
            session["owner_name"] = user["name"]
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    bid = owned_business_id()
    if not bid:
        flash("Please complete your business profile.", "warning")
        return redirect(url_for("profile"))
    products = db.one("SELECT COUNT(*) n FROM products WHERE business_id=?", (bid,))["n"]
    campaigns = db.one("SELECT COUNT(*) n FROM campaigns WHERE business_id=?", (bid,))["n"]
    active = db.one("SELECT COUNT(*) n FROM campaigns WHERE business_id=? AND status='Active'", (bid,))["n"]
    recent = db.all("SELECT * FROM campaigns WHERE business_id=? ORDER BY id DESC LIMIT 5", (bid,))
    summary = analytics_summary(bid)
    recs = build_recommendations(bid)[:2]
    return render_template("dashboard.html", products=products, campaigns=campaigns,
                           active=active, recent=recent, summary=summary, recs=recs)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    b = current_business()
    if request.method == "POST":
        values = (request.form.get("name","").strip(), request.form.get("category","Other"),
                  request.form.get("location","").strip(), request.form.get("description","").strip(),
                  b["id"])
        db.execute("UPDATE businesses SET name=?,category=?,location=?,description=? WHERE id=?", values)
        flash("Business profile updated.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html", b=b)

@app.route("/products", methods=["GET", "POST"])
@login_required
def products():
    bid = owned_business_id()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "Other").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Product name is required.", "danger")
            return redirect(url_for("products"))

        try:
            price = float(request.form.get("price") or 0)
            cost = float(request.form.get("cost") or 0)
        except (ValueError, TypeError):
            flash("Please enter valid numeric values.", "danger")
            return redirect(url_for("products"))

        if not math.isfinite(price) or not math.isfinite(cost):
            flash("Please enter valid price and cost values.", "danger")
            return redirect(url_for("products"))

        if price < 0 or cost < 0:
            flash("Price and cost cannot be negative.", "danger")
            return redirect(url_for("products"))

        db.execute("""
            INSERT INTO products
            (business_id, name, category, description, price, cost)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (bid, name, category, description, price, cost))

        flash("Product added successfully.", "success")
        return redirect(url_for("products"))

    items = db.all(
        "SELECT * FROM products WHERE business_id=? ORDER BY id DESC",
        (bid,)
    )

    return render_template("products.html", items=items)


@app.route("/products/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_product(item_id):
    db.execute(
        "DELETE FROM products WHERE id=? AND business_id=?",
        (item_id, owned_business_id())
    )
    flash("Product deleted if it belonged to your business.", "info")
    return redirect(url_for("products"))




@app.route("/content", methods=["GET", "POST"])
@login_required
def content():
    bid = owned_business_id()
    result = None
    if request.method == "POST":
        payload = {k: request.form.get(k,"").strip() for k in
                   ["product","description","price","audience","platform","language","objective","tone","format"]}
        result, mode = generate_ai("content", payload)
        db.execute("INSERT INTO generated_content(business_id,kind,input_json,output_text,mode) VALUES(?,?,?,?,?)",
                   (bid, "content", json.dumps(payload), result, mode))
        flash(f"Content generated ({mode} mode). You can edit and copy it below.", "success")
    history = db.all("SELECT * FROM generated_content WHERE business_id=? ORDER BY id DESC LIMIT 6", (bid,))
    return render_template("content.html", result=result, history=history)


@app.route("/campaigns", methods=["GET", "POST"])
@login_required
def campaigns():
    bid = owned_business_id()

    if request.method == "POST":
        payload = {
            k: request.form.get(k, "").strip()
            for k in [
                "product", "objective", "audience",
                "budget", "duration", "platform", "location"
            ]
        }

        try:
            budget = float(payload["budget"] or 0)
            duration = int(payload["duration"] or 7)
        except (ValueError, TypeError):
            flash("Please enter a valid budget and duration.", "danger")
            return redirect(url_for("campaigns"))

        if not math.isfinite(budget):
            flash("Please enter a valid campaign budget.", "danger")
            return redirect(url_for("campaigns"))

        if budget < 0:
            flash("Campaign budget cannot be negative.", "danger")
            return redirect(url_for("campaigns"))

        if duration <= 0:
            flash("Campaign duration must be greater than zero.", "danger")
            return redirect(url_for("campaigns"))

        result, mode = generate_ai("campaign", payload)

        db.execute("""
            INSERT INTO campaigns(
                business_id, name, objective, audience, budget,
                duration, platform, strategy, promotional_message,
                expected_kpis, status, mode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bid,
            request.form.get("campaign_name", "Campaign").strip() or "AI Campaign",
            payload["objective"],
            payload["audience"],
            budget,
            duration,
            payload["platform"],
            result,
            "Created with MarketMate AI",
            "Reach, engagement, leads and conversions (estimates)",
            "Planned",
            mode
        ))

        flash(f"Campaign plan saved ({mode} mode).", "success")
        return redirect(url_for("campaigns"))

    items = db.all(
        "SELECT * FROM campaigns WHERE business_id=? ORDER BY id DESC",
        (bid,)
    )

    return render_template("campaigns.html", items=items)

@login_required
def campaigns():
    bid = owned_business_id()
    if request.method == "POST":
        payload = {k: request.form.get(k,"").strip() for k in
                   ["product","objective","audience","budget","duration","platform","location"]}
        result, mode = generate_ai("campaign", payload)
        db.execute("""INSERT INTO campaigns(business_id,name,objective,audience,budget,duration,platform,
                      strategy,promotional_message,expected_kpis,status,mode)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (bid, request.form.get("campaign_name","Campaign").strip() or "AI Campaign",
                    payload["objective"], payload["audience"], float(payload["budget"] or 0),
                    int(payload["duration"] or 7), payload["platform"], result,
                    "Created with MarketMate AI", "Reach, engagement, leads and conversions (estimates)",
                    "Planned", mode))
        flash(f"Campaign plan saved ({mode} mode).", "success")
        return redirect(url_for("campaigns"))
    items = db.all("SELECT * FROM campaigns WHERE business_id=? ORDER BY id DESC", (bid,))
    return render_template("campaigns.html", items=items)

@app.route("/campaigns/status/<int:campaign_id>", methods=["POST"])
@login_required
def campaign_status(campaign_id):
    status = request.form.get("status")
    if status in ["Planned","Active","Completed"]:
        db.execute("UPDATE campaigns SET status=? WHERE id=? AND business_id=?",
                   (status, campaign_id, owned_business_id()))
    return redirect(url_for("campaigns"))

@app.route("/customers")
@login_required
def customers():
    bid = owned_business_id()
    segments = db.all("SELECT * FROM customer_segments WHERE business_id=? ORDER BY id", (bid,))
    return render_template("customers.html", segments=segments)

@app.route("/offers", methods=["GET", "POST"])
@login_required
def offers():
    bid = owned_business_id()
    result = None
    if request.method == "POST":
        payload = {k: request.form.get(k,"").strip() for k in
                   ["product","price","category","objective","target","margin"]}
        result, mode = generate_ai("offer", payload)
        db.execute("INSERT INTO promotional_offers(business_id,product,objective,target,offer_text,mode) VALUES(?,?,?,?,?,?)",
                   (bid,payload["product"],payload["objective"],payload["target"],result,mode))
        flash(f"Offer suggestion saved ({mode} mode).", "success")
    history = db.all("SELECT * FROM promotional_offers WHERE business_id=? ORDER BY id DESC LIMIT 8", (bid,))
    return render_template("offers.html", result=result, history=history)

@app.route("/analytics")
@login_required
def analytics():
    bid = owned_business_id()
    return render_template("analytics.html", summary=analytics_summary(bid),
        campaigns=db.all("SELECT * FROM campaigns WHERE business_id=? ORDER BY id DESC", (bid,)))

@app.route("/recommendations")
@login_required
def recommendations():
    return render_template("recommendations.html", recs=build_recommendations(owned_business_id()))

@app.route("/pricing")
def pricing():
    return render_template("pricing.html")

@app.route("/settings")
@login_required
def settings():
    return render_template("settings.html")

@app.route("/api/analytics")
@login_required
def api_analytics():
    return jsonify(analytics_summary(owned_business_id()))

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "true").lower() == "true")
