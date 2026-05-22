"""
CLS CashFlow CRM — Flask Application
=====================================
Local:   python app.py  →  http://localhost:5000
Netlify: deploy folder  →  automatic via netlify.toml
"""

import os
import stripe
from datetime import datetime, timedelta
from functools import wraps
from flask import (Flask, render_template, redirect, url_for,
                   session, request, jsonify)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-before-going-live")

# ── Stripe ────────────────────────────────────────────────────────────────────
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

STRIPE_PRICES = {
    "starter":    os.getenv("STRIPE_PRICE_STARTER"),
    "growth":     os.getenv("STRIPE_PRICE_GROWTH"),
    "enterprise": os.getenv("STRIPE_PRICE_ENTERPRISE"),
}

TRIAL_DAYS = 14

# ── Database (Supabase in production, dict locally) ───────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY")

if SUPABASE_URL and SUPABASE_KEY:
    from supabase import create_client
    _sb = create_client(SUPABASE_URL, SUPABASE_KEY)
    USE_DB = True
else:
    _sb = None
    USE_DB = False
    _local_users = {}   # local dev fallback — resets on restart


def db_get_user(email: str) -> dict | None:
    """Fetch a user by email."""
    if USE_DB:
        r = _sb.table("users").select("*").eq("email", email).execute()
        return r.data[0] if r.data else None
    return _local_users.get(email)


def db_get_user_by_stripe(customer_id: str) -> dict | None:
    """Fetch a user by their Stripe customer ID (used in webhooks)."""
    if USE_DB:
        r = (_sb.table("users")
               .select("*")
               .eq("stripe_customer_id", customer_id)
               .execute())
        return r.data[0] if r.data else None
    for u in _local_users.values():
        if u.get("stripe_customer_id") == customer_id:
            return u
    return None


def db_create_user(data: dict):
    """Insert a new user."""
    if USE_DB:
        _sb.table("users").insert(data).execute()
    else:
        _local_users[data["email"]] = data


def db_update_user(email: str, data: dict):
    """Update fields on an existing user."""
    if USE_DB:
        _sb.table("users").update(data).eq("email", email).execute()
    else:
        if email in _local_users:
            _local_users[email].update(data)


# ── Helpers ───────────────────────────────────────────────────────────────────
def trial_expired(user: dict) -> bool:
    if not user:
        return False
    if user.get("subscribed"):
        return False
    trial_start = user.get("trial_start")
    if not trial_start:
        return False
    if isinstance(trial_start, str):
        trial_start = datetime.fromisoformat(trial_start.replace("Z", "+00:00"))
    if hasattr(trial_start, "tzinfo") and trial_start.tzinfo:
        from datetime import timezone
        now = datetime.now(timezone.utc)
    else:
        now = datetime.now()
    return now > trial_start + timedelta(days=TRIAL_DAYS)


def days_remaining(user: dict) -> int | None:
    if not user:
        return TRIAL_DAYS
    if user.get("subscribed"):
        return None
    trial_start = user.get("trial_start")
    if not trial_start:
        return TRIAL_DAYS
    if isinstance(trial_start, str):
        trial_start = datetime.fromisoformat(trial_start.replace("Z", "+00:00"))
    if hasattr(trial_start, "tzinfo") and trial_start.tzinfo:
        from datetime import timezone
        trial_end = trial_start + timedelta(days=TRIAL_DAYS)
        remaining = (trial_end - datetime.now(timezone.utc)).days
    else:
        trial_end = trial_start + timedelta(days=TRIAL_DAYS)
        remaining = (trial_end - datetime.now()).days
    return max(0, remaining)


def current_user() -> dict | None:
    email = session.get("user_email")
    return db_get_user(email) if email else None


# ── Auth decorators ───────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_email"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def active_subscription(f):
    """Redirect to subscribe page when trial has expired."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = current_user()
        if not user:
            return redirect(url_for("login"))
        if trial_expired(user):
            return redirect(url_for("subscribe"))
        return f(*args, **kwargs)
    return decorated


# ── Public routes ─────────────────────────────────────────────────────────────
@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user     = db_get_user(email)
        if not user:
            return render_template("auth.html", panel="login",
                                   error="No account found with that email.")
        if not check_password_hash(user.get("password_hash", ""), password):
            return render_template("auth.html", panel="login",
                                   error="Incorrect password.")
        session["user_email"] = email
        return redirect(url_for("dashboard"))
    return render_template("auth.html", panel="login")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        name     = request.form.get("name", "").strip()
        biz      = request.form.get("biz", "").strip()
        phone    = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not email or not name or not password:
            return render_template("auth.html", panel="register",
                                   error="Please fill in all required fields.")
        if db_get_user(email):
            return render_template("auth.html", panel="register",
                                   error="An account with this email already exists.")

        db_create_user({
            "email":             email,
            "name":              name,
            "biz":               biz,
            "phone":             phone,
            "password_hash":     generate_password_hash(password),
            "trial_start":       datetime.utcnow().isoformat(),
            "subscribed":        False,
            "plan":              None,
            "stripe_customer_id": None,
            "stripe_sub_id":     None,
        })
        session["user_email"] = email
        return redirect(url_for("dashboard"))
    return render_template("auth.html", panel="register")


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        return render_template("auth.html", panel="forgot",
                               success="If that email is registered, a reset link has been sent.")
    return render_template("auth.html", panel="forgot")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


# ── App routes ────────────────────────────────────────────────────────────────
@app.route("/dashboard")
@login_required
@active_subscription
def dashboard():
    user = current_user()
    return render_template("app_main.html", user=user,
                           page="dashboard", days=days_remaining(user))


@app.route("/app/<page>")
@login_required
@active_subscription
def app_page(page):
    valid = {"clients","invoices","pipeline","overdue",
             "reports","automations","team","settings"}
    if page not in valid:
        return redirect(url_for("dashboard"))
    user = current_user()
    return render_template("app_main.html", user=user,
                           page=page, days=days_remaining(user))


# ── Payment routes ────────────────────────────────────────────────────────────
@app.route("/subscribe")
@login_required
def subscribe():
    user = current_user()
    return render_template("trial_expired.html", user=user)


@app.route("/subscribe/checkout", methods=["POST"])
@login_required
def checkout():
    user = current_user()
    plan = request.form.get("plan", "growth")

    if plan not in STRIPE_PRICES or not STRIPE_PRICES.get(plan):
        return render_template("trial_expired.html", user=user,
                               error="Invalid plan. Please try again.")
    try:
        if not user.get("stripe_customer_id"):
            customer = stripe.Customer.create(
                email=user["email"],
                name=user.get("name"),
                phone=user.get("phone"),
                metadata={"biz": user.get("biz", "")},
            )
            db_update_user(user["email"], {"stripe_customer_id": customer.id})
            user["stripe_customer_id"] = customer.id

        checkout_session = stripe.checkout.Session.create(
            customer=user["stripe_customer_id"],
            payment_method_types=["card"],
            line_items=[{"price": STRIPE_PRICES[plan], "quantity": 1}],
            mode="subscription",
            subscription_data={"metadata": {
                "plan": plan,
                "user_email": user["email"],
            }},
            success_url=(request.host_url +
                         f"subscribe/success?session_id={{CHECKOUT_SESSION_ID}}&plan={plan}"),
            cancel_url=request.host_url + "subscribe",
        )
        return redirect(checkout_session.url, code=303)

    except stripe.error.StripeError as e:
        return render_template("trial_expired.html", user=user,
                               error=f"Payment error: {e.user_message}")


@app.route("/subscribe/success")
@login_required
def subscribe_success():
    session_id = request.args.get("session_id")
    plan       = request.args.get("plan", "growth")
    user       = current_user()

    if session_id and user:
        try:
            cs = stripe.checkout.Session.retrieve(session_id)
            db_update_user(user["email"], {
                "subscribed":    True,
                "plan":          plan,
                "stripe_sub_id": cs.get("subscription"),
            })
        except Exception:
            pass

    return render_template("success.html", user=user, plan=plan)


# ── Stripe Webhook ────────────────────────────────────────────────────────────
@app.route("/stripe/webhook", methods=["POST"])
def stripe_webhook():
    payload        = request.get_data()
    sig_header     = request.headers.get("Stripe-Signature")
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        return jsonify({"error": "Invalid signature"}), 400

    if event["type"] == "customer.subscription.created":
        sub   = event["data"]["object"]
        email = sub.get("metadata", {}).get("user_email")
        plan  = sub.get("metadata", {}).get("plan", "growth")
        if email:
            db_update_user(email, {
                "subscribed":    True,
                "plan":          plan,
                "stripe_sub_id": sub["id"],
            })

    elif event["type"] == "invoice.payment_succeeded":
        customer_id = event["data"]["object"].get("customer")
        user = db_get_user_by_stripe(customer_id)
        if user:
            db_update_user(user["email"], {"subscribed": True})

    elif event["type"] == "customer.subscription.deleted":
        sub   = event["data"]["object"]
        email = sub.get("metadata", {}).get("user_email")
        if email:
            db_update_user(email, {"subscribed": False, "plan": None})

    return jsonify({"status": "ok"})


# ── Local dev ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port  = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    if not USE_DB:
        print("\n  ⚠  Running with in-memory storage (local dev only).")
        print("     Set SUPABASE_URL + SUPABASE_SERVICE_KEY for persistence.\n")
    print(f"  CLS CashFlow running → http://localhost:{port}\n")
    app.run(debug=debug, port=port)
