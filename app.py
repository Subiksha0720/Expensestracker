
from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import date
from decimal import Decimal

app = Flask(__name__)
app.secret_key = "change-this-to-a-long-random-secret"

# MYSQL CONNECTION
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Subiksha*2003",
        database="expense_tracker"
    )


# LOGIN REQUIRED DECORATOR
def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or len(password) < 8:
            flash("Enter valid details. Password must be at least 8 characters.")
            return redirect(url_for("register"))

        db = get_db()
        cursor = db.cursor()

        try:
            hashed = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (name,email,password) VALUES (%s,%s,%s)",
                (name, email, hashed)
            )
            db.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:
            flash("Email already registered.")

        finally:
            cursor.close()
            db.close()

    return render_template("register.html")


# LOGIN
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email=%s", (email,)
        )
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    uid = session["user_id"]

    cursor.execute("""
        SELECT
        COALESCE(SUM(CASE WHEN type='Income' THEN amount ELSE 0 END),0) AS income,
        COALESCE(SUM(CASE WHEN type='Expense' THEN amount ELSE 0 END),0) AS expenses
        FROM transactions
        WHERE user_id=%s
        AND MONTH(transaction_date)=MONTH(CURDATE())
        AND YEAR(transaction_date)=YEAR(CURDATE())
    """, (uid,))

    summary = cursor.fetchone()
    summary["balance"] = summary["income"] - summary["expenses"]

    cursor.execute("""
        SELECT * FROM transactions
        WHERE user_id=%s
        ORDER BY transaction_date DESC, transaction_id DESC
        LIMIT 5
    """, (uid,))
    recent = cursor.fetchall()

    cursor.execute("""
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id=%s AND type='Expense'
        AND MONTH(transaction_date)=MONTH(CURDATE())
        AND YEAR(transaction_date)=YEAR(CURDATE())
        GROUP BY category
    """, (uid,))
    categories = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "dashboard.html",
        summary=summary,
        recent=recent,
        categories=categories
    )


# ADD TRANSACTION
@app.route("/add-transaction", methods=["POST"])
@login_required
def add_transaction():
    title = request.form["title"].strip()
    amount = request.form["amount"]
    trans_type = request.form["type"]
    category = request.form["category"]
    payment = request.form["payment_method"]
    trans_date = request.form["transaction_date"]
    description = request.form.get("description", "")

    try:
        amount = Decimal(amount)
        parsed_date = date.fromisoformat(trans_date)

        if not title or amount <= 0 or amount > Decimal("99999999.99"):
            raise ValueError()

        if trans_type not in ("Income", "Expense"):
            raise ValueError()

    except (ValueError, TypeError):
        flash("Please enter valid transaction details.")
        return redirect(url_for("transactions"))

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        INSERT INTO transactions
        (user_id,title,amount,type,category,payment_method,
         transaction_date,description)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        session["user_id"], title, amount, trans_type,
        category, payment, parsed_date, description
    ))

    db.commit()
    cursor.close()
    db.close()

    flash("Transaction added successfully!")
    return redirect(url_for("transactions"))


# TRANSACTION HISTORY
@app.route("/transactions")
@login_required
def transactions():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    query = """
        SELECT * FROM transactions
        WHERE user_id=%s
    """
    params = [session["user_id"]]

    search = request.args.get("search", "").strip()
    category = request.args.get("category", "")
    trans_type = request.args.get("type", "")

    if search:
        query += " AND title LIKE %s"
        params.append("%" + search + "%")

    if category:
        query += " AND category=%s"
        params.append(category)

    if trans_type in ("Income", "Expense"):
        query += " AND type=%s"
        params.append(trans_type)

    query += " ORDER BY transaction_date DESC, transaction_id DESC"

    cursor.execute(query, tuple(params))
    records = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "transactions.html",
        records=records,
        search=search,
        category=category,
        trans_type=trans_type
    )


# EDIT TRANSACTION
@app.route("/edit/<int:tid>", methods=["POST"])
@login_required
def edit_transaction(tid):
    title = request.form["title"].strip()
    amount = request.form["amount"]
    category = request.form["category"]
    trans_type = request.form["type"]
    trans_date = request.form["transaction_date"]

    try:
        amount = Decimal(amount)
        parsed_date = date.fromisoformat(trans_date)

        if not title or amount <= 0 or amount > Decimal("99999999.99"):
            raise ValueError()
        if trans_type not in ("Income", "Expense"):
            raise ValueError()

    except (ValueError, TypeError):
        flash("Invalid transaction details.")
        return redirect(url_for("transactions"))

    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        UPDATE transactions
        SET title=%s, amount=%s, category=%s,
            type=%s, transaction_date=%s
        WHERE transaction_id=%s AND user_id=%s
    """, (
        title, amount, category, trans_type,
        parsed_date, tid, session["user_id"]
    ))

    db.commit()
    cursor.close()
    db.close()

    flash("Transaction updated.")
    return redirect(url_for("transactions"))


# DELETE TRANSACTION
@app.route("/delete/<int:tid>", methods=["POST"])
@login_required
def delete_transaction(tid):
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        DELETE FROM transactions
        WHERE transaction_id=%s AND user_id=%s
    """, (tid, session["user_id"]))

    db.commit()
    cursor.close()
    db.close()

    flash("Transaction deleted.")
    return redirect(url_for("transactions"))


# BUDGET MANAGEMENT
@app.route("/budget", methods=["GET", "POST"])
@login_required
def budget():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    uid = session["user_id"]

    if request.method == "POST":
        category = request.form["category"]
        amount = request.form["amount"]

        try:
            amount = Decimal(amount)
            if amount <= 0 or amount > Decimal("99999999.99"):
                raise ValueError()

        except (ValueError, TypeError):
            cursor.close()
            db.close()
            flash("Enter a valid budget amount.")
            return redirect(url_for("budget"))

        today = date.today()

        cursor.execute("""
            INSERT INTO budgets
            (user_id,category,amount_limit,month,year)
            VALUES (%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE amount_limit=VALUES(amount_limit)
        """, (uid, category, amount, today.month, today.year))

        db.commit()
        flash("Budget saved successfully!")

    cursor.execute("""
        SELECT b.category,b.amount_limit,
        COALESCE(SUM(t.amount),0) AS spent
        FROM budgets b
        LEFT JOIN transactions t
        ON t.user_id=b.user_id
        AND t.category=b.category
        AND t.type='Expense'
        AND MONTH(t.transaction_date)=b.month
        AND YEAR(t.transaction_date)=b.year
        WHERE b.user_id=%s
        AND b.month=MONTH(CURDATE())
        AND b.year=YEAR(CURDATE())
        GROUP BY b.budget_id,b.category,b.amount_limit
    """, (uid,))

    budgets = cursor.fetchall()
    cursor.close()
    db.close()

    return render_template("budget.html", budgets=budgets)


# REPORTS
@app.route("/reports")
@login_required
def reports():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    uid = session["user_id"]

    cursor.execute("""
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id=%s AND type='Expense'
        AND MONTH(transaction_date)=MONTH(CURDATE())
        AND YEAR(transaction_date)=YEAR(CURDATE())
        GROUP BY category
    """, (uid,))
    categories = cursor.fetchall()

    cursor.execute("""
        SELECT DATE_FORMAT(transaction_date,'%Y-%m') AS month,
        SUM(CASE WHEN type='Income' THEN amount ELSE 0 END) AS income,
        SUM(CASE WHEN type='Expense' THEN amount ELSE 0 END) AS expenses
        FROM transactions
        WHERE user_id=%s
        AND transaction_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
        GROUP BY DATE_FORMAT(transaction_date,'%Y-%m')
        ORDER BY month
    """, (uid,))
    monthly = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "reports.html",
        categories=categories,
        monthly=monthly
    )


if __name__ == "__main__":
    app.run(debug=True)
