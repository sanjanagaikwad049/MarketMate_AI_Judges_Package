import os, json, random
from database import db

def generate_ai(kind, data):
    key = os.getenv("GEMINI_API_KEY")
    if key:
        try:
            from google import genai
            client = genai.Client(api_key=key)
            prompt = f"""You are MarketMate AI, a practical marketing assistant for small local businesses.
Return clear, concise, actionable output in plain text. Avoid guaranteed sales claims.
Task: {kind}. Business input: {json.dumps(data, ensure_ascii=False)}"""
            response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
            if response.text:
                return response.text.strip(), "Gemini AI"
        except Exception:
            pass
    return demo_generate(kind, data), "Demo AI"

def demo_generate(kind, d):
    if kind == "content":
        product = d.get("product") or "our latest product"
        price = f" at ₹{d.get('price')}" if d.get("price") else ""
        audience = d.get("audience") or "you"
        return (f"✨ Something special is here! Discover {product}{price}.\n\n"
                f"Made with {audience} in mind. Drop by or message us to know more!\n\n"
                f"Tell us what you think in the comments. 💚\n\n"
                f"#ShopLocal #SmallBusiness #NewArrival #MarketMateAI\n\n"
                f"Campaign angle: {d.get('objective') or 'Build awareness'} | "
                f"Platform: {d.get('platform') or 'Instagram'} | Tone: {d.get('tone') or 'Friendly'}")
    if kind == "campaign":
        budget = float(d.get("budget") or 0)
        return (f"CAMPAIGN STRATEGY: {d.get('product') or 'Featured product'} – Local Discovery Drive\n\n"
                f"Audience: {d.get('audience') or 'Nearby potential customers'}\n"
                f"Objective: {d.get('objective') or 'Increase awareness'}\n"
                f"Suggested channel: {d.get('platform') or 'Instagram'} with WhatsApp follow-up.\n\n"
                f"Action plan:\n1. Publish a product introduction post.\n2. Share a short demo or behind-the-scenes story.\n"
                f"3. Invite enquiries through a clear call to action.\n4. Follow up with interested customers respectfully.\n\n"
                f"Illustrative budget split: 50% content/promotion, 30% local reach, 20% testing.\n"
                f"Budget entered: ₹{budget:.0f}. Duration: {d.get('duration') or 7} days.\n"
                f"Measure reach, saves, enquiries and confirmed purchases. These are targets to track, not guarantees.")
    if kind == "offer":
        price = float(d.get("price") or 0)
        margin = d.get("margin")
        safe = "Check product cost before publishing; do not discount below your required margin."
        if margin:
            safe = f"With the entered margin of {margin}%, verify all costs and taxes before applying the offer."
        return (f"RECOMMENDED OFFER: Value Bundle\n\n"
                f"Product: {d.get('product') or 'Selected product'}\n"
                f"Suggested mechanic: Bundle two complementary items for a small fixed saving rather than a deep discount.\n"
                f"Illustrative price reference: ₹{price:.2f}.\n"
                f"Target: {d.get('target') or 'Interested local shoppers'}\n"
                f"Objective: {d.get('objective') or 'Increase sales'}\n"
                f"Why it may work: It communicates value while encouraging a larger basket.\n"
                f"Guardrail: {safe}")
    return "Add more campaign data to receive a useful recommendation."

def analytics_summary(bid):
    campaigns = db.all("SELECT * FROM campaigns WHERE business_id=?", (bid,))
    # Clearly simulated demonstration metrics. No social platform connection is claimed.
    n = len(campaigns)
    active = sum(1 for c in campaigns if c["status"] == "Active")
    return {
        "total_campaigns": n, "active_campaigns": active,
        "reach": 12480 if n else 0, "engagement": 846 if n else 0,
        "clicks": 312 if n else 0, "leads": 74 if n else 0,
        "conversions": 29 if n else 0, "sales": 18650 if n else 0,
        "source": "Illustrative simulated metrics"
    }

def build_recommendations(bid):
    rows = db.all("SELECT * FROM campaigns WHERE business_id=?", (bid,))
    if not rows:
        return [{
            "issue":"Not enough campaign history",
            "improvement":"Create a campaign and record its reach, clicks and enquiries.",
            "reason":"There are no saved campaigns to evaluate yet.",
            "benefit":"Future suggestions can be based on your own results.",
            "priority":"High"
        }]
    return [
        {"issue":"Performance data is currently illustrative",
         "improvement":"Connect a social platform export or enter campaign results before making budget decisions.",
         "reason":"The prototype dashboard uses simulated demonstration metrics.",
         "benefit":"Recommendations can become evidence-based when real results are available.",
         "priority":"High"},
        {"issue":"Audience response may vary by platform",
         "improvement":"Test one message on two channels and compare enquiries per rupee spent.",
         "reason":"Different audiences use different channels and respond to different formats.",
         "benefit":"Helps identify a more efficient channel over time.",
         "priority":"Medium"}
    ]
