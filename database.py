import os, sqlite3
from contextlib import closing
from dotenv import load_dotenv
load_dotenv()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS businesses (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL UNIQUE, name TEXT NOT NULL,
 category TEXT, location TEXT, description TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS products (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, name TEXT NOT NULL,
 category TEXT, description TEXT, price REAL DEFAULT 0, cost REAL DEFAULT 0,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS campaigns (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, name TEXT, objective TEXT,
 audience TEXT, budget REAL DEFAULT 0, duration INTEGER DEFAULT 7, platform TEXT, strategy TEXT,
 promotional_message TEXT, expected_kpis TEXT, status TEXT DEFAULT 'Planned', mode TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS generated_content (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, kind TEXT, input_json TEXT,
 output_text TEXT, mode TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS customer_segments (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, name TEXT, characteristics TEXT,
 estimated_size INTEGER, strategy TEXT, offer TEXT, data_label TEXT DEFAULT 'Illustrative sample',
 FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS promotional_offers (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, product TEXT, objective TEXT,
 target TEXT, offer_text TEXT, mode TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS campaign_analytics (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, campaign_id INTEGER,
 reach INTEGER DEFAULT 0, engagement INTEGER DEFAULT 0, clicks INTEGER DEFAULT 0,
 leads INTEGER DEFAULT 0, conversions INTEGER DEFAULT 0, sales REAL DEFAULT 0,
 metric_date DATE, data_source TEXT DEFAULT 'Simulated',
 FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE,
 FOREIGN KEY(campaign_id) REFERENCES campaigns(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS ai_recommendations (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, issue TEXT,
 improvement TEXT, reason TEXT, benefit TEXT, priority TEXT,
 FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS subscriptions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER NOT NULL, plan TEXT DEFAULT 'Free',
 status TEXT DEFAULT 'Active', started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(business_id) REFERENCES businesses(id) ON DELETE CASCADE
);
"""

class DB:
    def __init__(self):
        self.path = os.getenv("SQLITE_PATH", "marketmate_demo.db")
    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn
    def execute(self, sql, params=()):
        with closing(self.connect()) as c:
            cur = c.execute(sql, params)
            c.commit()
            return cur.lastrowid
    def one(self, sql, params=()):
        with closing(self.connect()) as c:
            row = c.execute(sql, params).fetchone()
            return dict(row) if row else None
    def all(self, sql, params=()):
        with closing(self.connect()) as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]

db = DB()

def init_db():
    with closing(db.connect()) as c:
        c.executescript(SCHEMA)
        c.commit()
    seed_segments()

def seed_segments():
    # Segments are illustrative starter examples, not verified customer records.
    for b in db.all("SELECT id FROM businesses"):
        count = db.one("SELECT COUNT(*) n FROM customer_segments WHERE business_id=?", (b["id"],))["n"]
        if not count:
            rows = [
                ("New customers","First-time shoppers or people discovering the store",42,"Welcome message and introductory product education","First-visit benefit"),
                ("Returning customers","Customers who have purchased before",28,"Share new arrivals and relevant reminders","Loyalty points or bundle"),
                ("Price-conscious shoppers","Customers who respond to clear value offers",35,"Promote bundles and value packs","Limited bundle offer"),
                ("Frequent buyers","Customers with repeated purchases, if tracked",15,"Reward repeat engagement","Loyalty reward")
            ]
            for r in rows:
                db.execute("INSERT INTO customer_segments(business_id,name,characteristics,estimated_size,strategy,offer) VALUES(?,?,?,?,?,?)",
                           (b["id"],)+r)
