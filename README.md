# MarketMate AI – Smart Marketing Assistant for Small Businesses

A Flask prototype for small business owners to create marketing content, plan campaigns,
organise product information, explore customer segments, generate promotional ideas and
review illustrative analytics.

## What is included
- Registration, login and logout with password hashing
- Per-user business profile and product management
- AI content generation with editable output
- Campaign planning and saved campaign management
- Customer segments clearly labelled as illustrative starter examples
- Promotional offer suggestions with margin guardrails
- Analytics dashboard with simulated data labels
- AI improvement recommendations that disclose data limitations
- Proposed Free / Starter / Professional pricing page
- Responsive emerald-green SaaS interface

## Quick start (Windows + VS Code)
1. Install Python 3.10+.
2. Extract the ZIP and open the `MarketMate_AI` folder in VS Code.
3. Open Terminal in VS Code and run:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   ```

4. Open `.env`, replace `SECRET_KEY` with a long random value.
5. Optional: add your Gemini API key to `GEMINI_API_KEY`. Keep it only in `.env`.
6. Run:

   ```powershell
   python app.py
   ```

7. Open http://127.0.0.1:5000

The first run creates `marketmate_demo.db` automatically. The local judging build uses
SQLite as a zero-configuration demo database so judges can run it without installing a
database server. The project includes a MySQL schema reference in `database/schema.sql`;
for a production deployment, replace the database adapter with a MySQL connector and
apply the documented relational schema. Do not describe the SQLite demo as a live MySQL
deployment.

## Demo AI and Gemini
- If `GEMINI_API_KEY` is blank or the API cannot be reached, the app uses Demo AI.
- Demo AI produces deterministic, editable sample content and campaign/offer plans.
- The interface labels which mode generated the result.
- API keys are never placed in browser JavaScript.

## Judge demonstration flow
1. Register a sample business, e.g. “Green Basket”, category Grocery, location Bidar.
2. Add a product with price and cost.
3. Generate a social caption in Content Studio.
4. Create a campaign and save it.
5. View customer segments and note that they are illustrative starter segments.
6. Generate a promotional offer.
7. Open Analytics and explain that figures are simulated, not connected social-platform data.
8. Open AI Recommendations and explain how the system handles insufficient/illustrative data.

## GitHub
Create a new empty GitHub repository, then from this folder run:

```bash
git init
git add .
git commit -m "Build MarketMate AI prototype"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Never commit `.env`, API keys, passwords or the generated SQLite database.

## Important prototype limitations (be transparent with judges)
- This is a local demonstration prototype, not a hosted production SaaS.
- The default local database is SQLite to make judging setup easy; MySQL is the intended production database and a schema reference is included.
- Analytics values are illustrative simulated metrics; no Instagram/Facebook account is connected.
- Customer segment sizes are sample estimates, not identified real customers.
- Subscription plans are proposed product tiers, not live payment plans.
- Gemini API calls require a valid key and internet access; Demo AI mode works without one.
- File upload, social scheduling, real platform integrations, billing, and admin moderation are future extensions.

## Security notes
This prototype hashes passwords and scopes business records to the logged-in user.
Before public deployment, add CSRF protection, rate limiting, secure cookie settings,
production WSGI hosting, stronger validation, migrations, audit logging, and a production
database adapter. Set `FLASK_DEBUG=false` and use a secure `SECRET_KEY`.
