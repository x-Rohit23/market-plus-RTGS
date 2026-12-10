"""
app.py - Main Flask application for MarketPulse Analytics.

EDUCATIONAL SIMULATOR ONLY: no real money moves and no bank systems are contacted.
"""
import os
import re
import sqlite3
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_bcrypt import Bcrypt
from werkzeug.middleware.proxy_fix import ProxyFix

from calculators import format_inr, parse_number, sip_projection, slab_table, transfer_charges
from config import IS_PRODUCTION, Config
from database import get_db, init_db

app = Flask(__name__)
app.config.from_object(Config)
if IS_PRODUCTION:
    # Render terminates HTTPS at its proxy; trust its X-Forwarded-* headers.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)


@app.after_request
def set_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if IS_PRODUCTION:
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Strict-Transport-Security", "max-age=63072000")
    return response
bcrypt = Bcrypt(app)
init_db(app)
app.jinja_env.filters["inr"] = format_inr

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def login_required(view):
    """Decorator: send visitors to the login page if they are not signed in."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    form = {"username": "", "email": ""}
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        form = {"username": username, "email": email}

        errors = []
        if not USERNAME_PATTERN.match(username):
            errors.append("Username must be 3-30 characters: letters, numbers or underscore.")
        if not EMAIL_PATTERN.match(email) or len(email) > 120:
            errors.append("Please enter a valid email address.")
        if len(password) < 8 or len(password) > 72:
            errors.append("Password must be between 8 and 72 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")

        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("register.html", form=form), 400

        hashed = bcrypt.generate_password_hash(password).decode("utf-8")
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("That username or email is already registered.", "danger")
            return render_template("register.html", form=form), 400

        flash("Account created successfully. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("login.html", email=email), 400

        user = get_db().execute(
            "SELECT id, username, password FROM users WHERE email = ?", (email,)
        ).fetchone()

        if user is None or not bcrypt.check_password_hash(user["password"], password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html", email=email), 401

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash(f"Welcome back, {user['username']}!", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html", email=email)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Dashboard (expanded with real statistics in Stage 6)
# ---------------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ---------------------------------------------------------------------------
# Calculators (GET forms so results can be bookmarked or shared)
# ---------------------------------------------------------------------------

@app.route("/calculators/sip")
@login_required
def sip_calculator():
    form = {
        "monthly": request.args.get("monthly", "5000"),
        "rate": request.args.get("rate", "12"),
        "years": request.args.get("years", "10"),
    }
    result, error = None, None
    if "monthly" in request.args:
        try:
            result = sip_projection(
                parse_number(form["monthly"]),
                parse_number(form["rate"]),
                parse_number(form["years"]),
            )
        except ValueError as exc:
            error = str(exc)
    return render_template("sip.html", form=form, result=result, error=error), (400 if error else 200)


@app.route("/calculators/charges")
@login_required
def charges_calculator():
    mode = request.args.get("mode", "RTGS").strip().upper()
    valid_mode = mode in ("RTGS", "NEFT")
    form = {"mode": mode if valid_mode else "RTGS", "amount": request.args.get("amount", "")}
    result, comparison, error = None, None, None
    if not valid_mode:
        error = "Choose a transfer mode: RTGS or NEFT."
    elif form["amount"]:
        amount = parse_number(form["amount"])
        try:
            result = transfer_charges(form["mode"], amount)
            other = "NEFT" if form["mode"] == "RTGS" else "RTGS"
            try:
                comparison = transfer_charges(other, amount)
            except ValueError:
                comparison = None
        except ValueError as exc:
            error = str(exc)
    return render_template(
        "charges.html",
        form=form,
        result=result,
        comparison=comparison,
        error=error,
        slabs={"RTGS": slab_table("RTGS"), "NEFT": slab_table("NEFT")},
    ), (400 if error else 200)


@app.errorhandler(404)
def not_found(error):
    return f'<p>Page not found. <a href="{url_for("index")}">Go home</a></p>', 404


if __name__ == "__main__":
    # Local development only. In production Render runs: gunicorn app:app
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG", "1") == "1" and not IS_PRODUCTION,
    )
