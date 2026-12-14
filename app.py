import os
import json
import math
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, jsonify
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from config import Config
from database.db import get_db, close_db
from database.init_db import init_db


# -----------------------------------
# FLASK APPLICATION
# -----------------------------------

app = Flask(__name__)
app.config.from_object(Config)

os.makedirs(app.instance_path, exist_ok=True)

app.teardown_appcontext(close_db)


# -----------------------------------
# DATABASE INITIALIZATION
# -----------------------------------

with app.app_context():
    init_db()


# -----------------------------------
# LOGIN REQUIRED DECORATOR
# -----------------------------------

def login_required(view):

    @wraps(view)
    def wrapped_view(**kwargs):

        print("DASHBOARD SESSION:", dict(session))

        if "user_id" not in session:

            print("USER SESSION NOT FOUND")

            flash("Please login first.", "warning")

            return redirect(url_for("login"))

        print("USER SESSION FOUND")

        return view(**kwargs)

    return wrapped_view


# -----------------------------------
# HOME
# -----------------------------------

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# -----------------------------------
# REGISTER
# -----------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        if not username or not email or not password:

            flash("All fields are required.", "danger")

            return redirect(url_for("register"))

        if len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

            return redirect(url_for("register"))

        db = get_db()

        try:

            db.execute(
                """
                INSERT INTO users (username, email, password)
                VALUES (?, ?, ?)
                """,
                (
                    username,
                    email,
                    generate_password_hash(password)
                )
            )

            db.commit()

            flash(
                "Registration successful. Please login.",
                "success"
            )

            return redirect(url_for("login"))

        except Exception as e:

            db.rollback()

            print("REGISTRATION ERROR:", e)

            flash(
                "Email already registered or invalid details.",
                "danger"
            )

    return render_template("register.html")


# -----------------------------------
# LOGIN
# -----------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            """
            SELECT * FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if user and check_password_hash(
            user["password"], password
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]

            print("LOGIN SUCCESS")
            print("LOGIN SESSION:", dict(session))

            return redirect(url_for("dashboard"))

        flash(
            "Invalid email or password.",
            "danger"
        )

        print("LOGIN FAILED")

    return render_template("login.html")


# -----------------------------------
# LOGOUT
# -----------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("login"))


# -----------------------------------
# DASHBOARD
# -----------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    stats = db.execute(
        "SELECT COUNT(*) AS total, COALESCE(SUM(total), 0) AS value FROM calculations WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()
    breakdown = db.execute(
        "SELECT calculator_type, COUNT(*) AS count FROM calculations WHERE user_id = ? GROUP BY calculator_type",
        (session["user_id"],)
    ).fetchall()
    recent = db.execute(
        "SELECT * FROM calculations WHERE user_id = ? ORDER BY created_at DESC LIMIT 8",
        (session["user_id"],)
    ).fetchall()
    return render_template("dashboard.html", stats=stats, breakdown=breakdown, recent=recent)


# -----------------------------------
# TRANSACTIONS
# -----------------------------------

@app.route("/transactions")
@login_required
def transactions():
    return redirect(url_for("history"))


# -----------------------------------
# ANALYTICS
# -----------------------------------

@app.route("/analytics")
@login_required
def analytics():
    db = get_db()
    daily = db.execute("""
        SELECT DATE(created_at) AS day, COUNT(*) AS total,
               COALESCE(SUM(total), 0) AS amount
        FROM calculations
        WHERE user_id = ?
        GROUP BY DATE(created_at)
        ORDER BY day
    """, (session["user_id"],)).fetchall()
    types = db.execute("""
        SELECT calculator_type, COUNT(*) AS count,
               COALESCE(SUM(total), 0) AS value
        FROM calculations
        WHERE user_id = ?
        GROUP BY calculator_type
    """, (session["user_id"],)).fetchall()
    return render_template("analytics.html", daily=daily, types=types)


# -----------------------------------
# ANOMALIES
# -----------------------------------

@app.route("/anomalies")
@login_required
def anomalies():
    return redirect(url_for("dashboard"))


# -----------------------------------
# SMART FINANCIAL CALCULATORS
# -----------------------------------

def save_calculation(calculator_type, amount, charge, total, result_data):
    db = get_db()
    db.execute(
        "INSERT INTO calculations (user_id, calculator_type, amount, charge, total, result_data) VALUES (?, ?, ?, ?, ?, ?)",
        (session["user_id"], calculator_type, amount, charge, total, json.dumps(result_data))
    )
    db.commit()


def valid_number(value, minimum=0, maximum=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number < minimum:
        return None
    if maximum is not None and number > maximum:
        return None
    return number


@app.route("/rtgs", methods=["GET", "POST"])
@login_required
def rtgs_calculator():
    result = None
    if request.method == "POST":
        try:
            amount = valid_number(request.form.get("amount"), minimum=0, maximum=100000000000)
            if amount is None:
                flash("Enter a valid transaction amount.", "danger")
            elif amount < 200000:
                flash("RTGS is available for ₹2 lakh and above.", "danger")
            else:
                charge = 25 if amount <= 500000 else 50 if amount <= 1000000 else 75 if amount <= 5000000 else 100
                total = amount + charge
                result = {"amount": amount, "charge": charge, "total": total}
                save_calculation("RTGS", amount, charge, total, result)
                flash("RTGS calculation saved to history.", "success")
        except (TypeError, ValueError):
            flash("Enter a valid transaction amount.", "danger")
    return render_template("rtgs.html", result=result)


@app.route("/neft", methods=["GET", "POST"])
@login_required
def neft_calculator():
    result = None
    if request.method == "POST":
        try:
            amount = valid_number(request.form.get("amount", 0), 0)
            if amount is None or amount <= 0:
                flash("Enter a valid transaction amount.", "danger")
            else:
                charge = 2.5 if amount <= 10000 else 5 if amount <= 100000 else 15 if amount <= 200000 else 25
                total = amount + charge
                result = {"amount": amount, "charge": charge, "total": total}
                save_calculation("NEFT", amount, charge, total, result)
                flash("NEFT calculation saved to history.", "success")
        except (TypeError, ValueError):
            flash("Enter a valid transaction amount.", "danger")
    return render_template("neft.html", result=result)


@app.route("/sip", methods=["GET", "POST"])
@login_required
def sip_calculator():
    result = None
    if request.method == "POST":
        try:
            monthly = valid_number(request.form.get("monthly", 0), 0)
            annual_rate = valid_number(request.form.get("annual_rate", 0), 0, 100)
            years = valid_number(request.form.get("years", 0), 1, 50)
            if monthly is None or monthly <= 0 or annual_rate is None or years is None:
                flash("Enter valid SIP inputs.", "danger")
            else:
                years = int(years)
                months = years * 12
                monthly_rate = annual_rate / 12 / 100
                future_value = monthly * months if monthly_rate == 0 else monthly * (((1 + monthly_rate) ** months - 1) / monthly_rate) * (1 + monthly_rate)
                invested = monthly * months
                profit = future_value - invested
                result = {
                    "monthly": monthly,
                    "annual_rate": annual_rate,
                    "years": years,
                    "invested": invested,
                    "future_value": future_value,
                    "profit": profit
                }
                save_calculation("SIP", invested, profit, future_value, result)
                flash("SIP calculation saved to history.", "success")
        except (TypeError, ValueError, OverflowError):
            flash("Enter valid SIP values.", "danger")
    return render_template("sip.html", result=result)


@app.route("/history")
@login_required
def history():
    records = get_db().execute(
        "SELECT * FROM calculations WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],)
    ).fetchall()
    return render_template("history.html", records=records)


@app.route("/history/<int:record_id>/delete", methods=["POST"])
@login_required
def delete_history(record_id):
    get_db().execute(
        "DELETE FROM calculations WHERE id = ? AND user_id = ?",
        (record_id, session["user_id"])
    )
    get_db().commit()
    flash("Calculation removed from history.", "success")
    return redirect(url_for("history"))


# -----------------------------------
# MODERN MARKETPLUS ROUTES
# -----------------------------------

@app.route("/register-modern", methods=["GET", "POST"])
def register_modern():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not username or not email or not password:
            flash("All fields are required.", "danger")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
        else:
            db = get_db()
            try:
                db.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                           (username, email, generate_password_hash(password)))
                db.commit()
                flash("Registration successful. Please login.", "success")
                return redirect(url_for("login_modern"))
            except Exception:
                db.rollback()
                flash("Email already registered or invalid details.", "danger")
    return render_template("register.html")


@app.route("/login-modern", methods=["GET", "POST"])
def login_modern():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard_modern"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/dashboard-modern")
@login_required
def dashboard_modern():
    db = get_db()
    stats = db.execute("SELECT COUNT(*) AS total, COALESCE(SUM(total), 0) AS value FROM calculations WHERE user_id = ?", (session["user_id"],)).fetchone()
    breakdown = db.execute("SELECT calculator_type, COUNT(*) AS count FROM calculations WHERE user_id = ? GROUP BY calculator_type", (session["user_id"],)).fetchall()
    recent = db.execute("SELECT * FROM calculations WHERE user_id = ? ORDER BY created_at DESC LIMIT 8", (session["user_id"],)).fetchall()
    return render_template("dashboard.html", stats=stats, breakdown=breakdown, recent=recent)


# -----------------------------------
# HEALTH CHECK
# -----------------------------------

@app.route("/health")
def health():

    return jsonify({
        "status": "success",
        "message": "MarketPulse backend is running"
    })


# -----------------------------------
# CALCULATOR JSON APIs
# -----------------------------------

@app.route("/api/calculate/rtgs", methods=["POST"])
@login_required
def api_rtgs():
    data = request.get_json(silent=True) or {}
    amount = valid_number(data.get("amount"), 0, 100000000000)
    if amount is None:
        return jsonify({"success": False, "error": "Enter a valid transaction amount."}), 400

    if amount < 200000:
        return jsonify({"success": False, "error": "RTGS is available for ₹2 lakh and above."}), 400

    charge = 25 if amount <= 500000 else 50 if amount <= 1000000 else 75 if amount <= 5000000 else 100
    total = amount + charge
    result = {"amount": amount, "charge": charge, "total": total}
    save_calculation("RTGS", amount, charge, total, result)
    return jsonify({"success": True, "result": result})


@app.route("/api/calculate/neft", methods=["POST"])
@login_required
def api_neft():
    data = request.get_json(silent=True) or {}
    amount = valid_number(data.get("amount"), 0, 100000000000)
    if amount is None or amount <= 0:
        return jsonify({"success": False, "error": "Enter an amount greater than zero."}), 400

    charge = 2.5 if amount <= 10000 else 5 if amount <= 100000 else 15 if amount <= 200000 else 25
    total = amount + charge
    result = {"amount": amount, "charge": charge, "total": total}
    save_calculation("NEFT", amount, charge, total, result)
    return jsonify({"success": True, "result": result})


@app.route("/api/calculate/sip", methods=["POST"])
@login_required
def api_sip():
    data = request.get_json(silent=True) or {}
    monthly = valid_number(data.get("monthly"), 0, 1000000000)
    annual_rate = valid_number(data.get("annual_rate"), 0, 100)
    years = valid_number(data.get("years"), 1, 50)
    if monthly is None or monthly <= 0 or annual_rate is None or years is None:
        return jsonify({"success": False, "error": "Enter valid SIP values."}), 400
    years = int(years)
    months = years * 12
    monthly_rate = annual_rate / 12 / 100
    future_value = monthly * months if monthly_rate == 0 else monthly * (((1 + monthly_rate) ** months - 1) / monthly_rate) * (1 + monthly_rate)
    invested = monthly * months
    profit = future_value - invested
    result = {"monthly": monthly, "annual_rate": annual_rate, "years": years, "invested": invested, "future_value": future_value, "profit": profit}
    save_calculation("SIP", invested, profit, future_value, result)
    return jsonify({"success": True, "result": result})


@app.route("/api/history")
@login_required
def api_history():
    records = get_db().execute(
        "SELECT id, calculator_type, amount, charge, total, created_at FROM calculations WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],)
    ).fetchall()
    return jsonify({"success": True, "records": [dict(record) for record in records]})


# -----------------------------------
# CAPITAL GAINS CALCULATOR
# -----------------------------------

@app.route("/capital-gains", methods=["GET", "POST"])
@login_required
def capital_gains_calculator():
    result = None
    if request.method == "POST":
        purchase = valid_number(request.form.get("purchase"), 0)
        sale = valid_number(request.form.get("sale"), 0)
        expenses = valid_number(request.form.get("expenses", 0), 0)
        holding_months = valid_number(request.form.get("holding_months"), 0, 1000)
        if purchase is None or purchase <= 0 or sale is None or sale < 0 or expenses is None or holding_months is None:
            flash("Enter valid purchase, sale, expense, and holding-period values.", "danger")
        else:
            purchase, sale, expenses = round(purchase, 2), round(sale, 2), round(expenses, 2)
            holding_months = int(holding_months)
            gain = max(sale - purchase - expenses, 0)
            loss = max(purchase + expenses - sale, 0)
            if holding_months <= 12:
                gain_type, tax_rate, exemption = "STCG", 20.0, 0.0
            else:
                gain_type, tax_rate, exemption = "LTCG", 12.5, 125000.0
            taxable_gain = max(gain - exemption, 0)
            base_tax = taxable_gain * tax_rate / 100
            cess = base_tax * 0.04
            total_tax = base_tax + cess
            result = {"gain_type": gain_type, "gain": gain, "loss": loss, "exemption": exemption, "taxable_gain": taxable_gain, "tax_rate": tax_rate, "base_tax": base_tax, "cess": cess, "total_tax": total_tax, "net_gain": gain - total_tax, "holding_months": holding_months, "purchase": purchase, "sale": sale, "expenses": expenses}
            save_calculation(gain_type, purchase, total_tax, sale - total_tax, result)
            flash(f"{gain_type} calculation saved to history.", "success")
    return render_template("capital_gains.html", result=result)


@app.after_request
def prevent_auth_page_caching(response):
    if request.endpoint in {"login", "register", "login_modern", "register_modern"}:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# -----------------------------------
# RUN APPLICATION
# -----------------------------------

if __name__ == "__main__":

    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", False))
