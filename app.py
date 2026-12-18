
import sqlite3
import os
from pathlib import Path
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename


app = Flask(__name__)
app.secret_key = "foodhaven-secret-key"

DATABASE = Path(__file__).parent / "foodhaven.db"

UPLOAD_FOLDER = Path(__file__).parent / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# DATABASE CONNECTION

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# CREATE DONATIONS TABLE

# DATABASE INITIALIZATION

def init_db():
    conn = get_db_connection()

    try:
        # CREATE USERS TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_type TEXT NOT NULL,
                full_name TEXT NOT NULL,
                organisation_name TEXT,
                organisation_type TEXT,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # CREATE DONATIONS TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS donations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                donor_id INTEGER NOT NULL,
                receiver_id INTEGER,
                food_name TEXT NOT NULL,
                quantity TEXT NOT NULL,
                category TEXT NOT NULL,
                servings INTEGER NOT NULL,
                preparation_datetime TEXT NOT NULL,
                pickup_deadline TEXT NOT NULL,
                pickup_address TEXT NOT NULL,
                image_filename TEXT,
                status TEXT NOT NULL DEFAULT 'Available',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (donor_id) REFERENCES users(id),
                FOREIGN KEY (receiver_id) REFERENCES users(id)
            )
        """)

        # SAVE DATABASE CHANGES
        conn.commit()

    finally:
        # CLOSE CONNECTION AFTER DATABASE OPERATIONS
        conn.close()


# DATABASE INITIALIZATION

def init_db():
    conn = get_db_connection()

    # CREATE USERS TABLE FIRST
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_type TEXT NOT NULL,
            full_name TEXT NOT NULL,
            organisation_name TEXT,
            organisation_type TEXT,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # CREATE DONATIONS TABLE
    conn.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_id INTEGER NOT NULL,
            receiver_id INTEGER,
            food_name TEXT NOT NULL,
            quantity TEXT NOT NULL,
            category TEXT NOT NULL,
            servings INTEGER NOT NULL,
            preparation_datetime TEXT NOT NULL,
            pickup_deadline TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            image_filename TEXT,
            status TEXT NOT NULL DEFAULT 'Available',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (donor_id) REFERENCES users(id),
            FOREIGN KEY (receiver_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


    conn.commit()
    conn.close()


# LOGIN PROTECTION

def login_required(role=None):

    def decorator(view_function):

        @wraps(view_function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))

            if role and session.get("user_type") != role:
                flash("You are not authorised to access this page.", "danger")
                return redirect(url_for("dashboard"))

            return view_function(*args, **kwargs)

        return wrapper

    return decorator


# IMAGE VALIDATION

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# UPDATE EXPIRED DONATIONS

def update_expired_donations(conn):

    current_time = datetime.now().strftime("%Y-%m-%dT%H:%M")

    conn.execute("""
        UPDATE donations
        SET status = 'Expired'
        WHERE status IN (
            'Available',
            'Accepted',
            'Ready for Pickup'
        )
        AND pickup_deadline < ?
    """, (current_time,))

    conn.commit()


# HOME PAGE

@app.route("/")
def home():
    return render_template("index.html")


# DONOR REGISTRATION

@app.route("/register/donor", methods=["GET", "POST"])
def donor_register():

    if request.method == "POST":

        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")

        if not all([name, email, phone, address, password]):
            return render_template(
                "donor_register.html",
                error="Please fill in all required fields."
            )

        password_hash = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users
                (user_type, full_name, email, phone, address, password_hash)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                "Donor", name, email, phone, address, password_hash
            ))

            conn.commit()

            return render_template(
                "donor_register.html",
                success="Donor registration completed successfully! Please log in."
            )

        except sqlite3.IntegrityError:

            return render_template(
                "donor_register.html",
                error="This email address is already registered."
            )

        finally:
            conn.close()

    return render_template("donor_register.html")


# RECEIVER REGISTRATION

@app.route("/register/receiver", methods=["GET", "POST"])
def receiver_register():

    if request.method == "POST":

        name = request.form.get("full_name", "").strip()
        organisation = request.form.get("organisation_name", "").strip()
        organisation_type = request.form.get("organisation_type", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")

        if not all([name, email, phone, address, password]):
            return render_template(
                "receiver_register.html",
                error="Please fill in all required fields."
            )

        password_hash = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users
                (
                    user_type, full_name, organisation_name,
                    organisation_type, email, phone, address,
                    password_hash
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                "Receiver", name, organisation,
                organisation_type, email, phone, address,
                password_hash
            ))

            conn.commit()

            return render_template(
                "receiver_register.html",
                success="Receiver registration completed successfully! Please log in."
            )

        except sqlite3.IntegrityError:

            return render_template(
                "receiver_register.html",
                error="This email address is already registered."
            )

        finally:
            conn.close()

    return render_template("receiver_register.html")


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password_hash"], password):

            session.clear()

            session["user_id"] = user["id"]
            session["user_type"] = user["user_type"]
            session["full_name"] = user["full_name"]

            return redirect(url_for("dashboard"))

        return render_template(
            "login.html",
            error="Invalid email address or password."
        )

    return render_template("login.html")


# LOGOUT

@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out.", "info")

    return redirect(url_for("home"))


# DASHBOARD

@app.route("/dashboard")
@login_required()
def dashboard():

    conn = get_db_connection()

    update_expired_donations(conn)

    if session["user_type"] == "Donor":

        donations = conn.execute("""
            SELECT
                d.*,
                u.full_name AS receiver_name
            FROM donations d
            LEFT JOIN users u
                ON d.receiver_id = u.id
            WHERE d.donor_id = ?
            ORDER BY d.created_at DESC
        """, (session["user_id"],)).fetchall()

    else:

        donations = conn.execute("""
            SELECT
                d.*,
                u.full_name AS donor_name,
                u.phone AS donor_phone
            FROM donations d
            JOIN users u
                ON d.donor_id = u.id
            WHERE
                d.status = 'Available'
                OR d.receiver_id = ?
            ORDER BY d.created_at DESC
        """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        donations=donations
    )


# ADD FOOD DONATION

@app.route("/donation/add", methods=["GET", "POST"])
@login_required("Donor")
def add_donation():

    if request.method == "POST":

        food_name = request.form.get("food_name", "").strip()
        quantity = request.form.get("quantity", "").strip()
        category = request.form.get("category", "").strip()
        servings = request.form.get("servings", "").strip()

        preparation = request.form.get(
            "preparation_datetime", ""
        ).strip()

        deadline = request.form.get(
            "pickup_deadline", ""
        ).strip()

        pickup_address = request.form.get(
            "pickup_address", ""
        ).strip()

        image = request.files.get("food_image")

        if not all([
            food_name, quantity, category, servings,
            preparation, deadline, pickup_address
        ]):

            return render_template(
                "add_donation.html",
                error="Please fill in all required fields."
            )

        try:

            servings = int(servings)

            preparation_date = datetime.fromisoformat(preparation)
            deadline_date = datetime.fromisoformat(deadline)

            if servings < 1:
                raise ValueError

            if deadline_date <= datetime.now():

                return render_template(
                    "add_donation.html",
                    error="Pickup deadline must be in the future."
                )

            if preparation_date > deadline_date:

                return render_template(
                    "add_donation.html",
                    error="Preparation time cannot be after the pickup deadline."
                )

        except ValueError:

            return render_template(
                "add_donation.html",
                error="Please enter valid servings and dates."
            )

        image_filename = None

        if image and image.filename:

            if not allowed_file(image.filename):

                return render_template(
                    "add_donation.html",
                    error="Please upload PNG, JPG, JPEG or WEBP images only."
                )

            safe_name = secure_filename(image.filename)

            image_filename = (
                datetime.now().strftime("%Y%m%d%H%M%S%f")
                + "_"
                + safe_name
            )

            image.save(UPLOAD_FOLDER / image_filename)

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO donations (
                donor_id, food_name, quantity, category,
                servings, preparation_datetime,
                pickup_deadline, pickup_address,
                image_filename, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available')
        """, (
            session["user_id"],
            food_name,
            quantity,
            category,
            servings,
            preparation,
            deadline,
            pickup_address,
            image_filename
        ))

        conn.commit()
        conn.close()

        flash("Your food donation has been posted successfully!", "success")

        return redirect(url_for("dashboard"))

    return render_template("add_donation.html")


# RECEIVER ACCEPTS DONATION

@app.route("/donation/<int:donation_id>/accept", methods=["POST"])
@login_required("Receiver")
def accept_donation(donation_id):

    conn = get_db_connection()

    update_expired_donations(conn)

    donation = conn.execute("""
        SELECT * FROM donations
        WHERE id = ?
    """, (donation_id,)).fetchone()

    if not donation:

        conn.close()

        flash("Donation not found.", "danger")

        return redirect(url_for("dashboard"))

    if donation["status"] != "Available":

        conn.close()

        flash("This donation is no longer available.", "warning")

        return redirect(url_for("dashboard"))

    conn.execute("""
        UPDATE donations
        SET status = 'Accepted',
            receiver_id = ?
        WHERE id = ?
          AND status = 'Available'
    """, (
        session["user_id"],
        donation_id
    ))

    conn.commit()
    conn.close()

    flash("Donation accepted successfully!", "success")

    return redirect(url_for("dashboard"))


# DONOR MARKS FOOD READY FOR PICKUP

@app.route("/donation/<int:donation_id>/ready", methods=["POST"])
@login_required("Donor")
def mark_ready(donation_id):

    conn = get_db_connection()

    donation = conn.execute("""
        SELECT * FROM donations
        WHERE id = ?
    """, (donation_id,)).fetchone()

    if not donation or donation["donor_id"] != session["user_id"]:

        conn.close()

        flash("Donation not found.", "danger")

        return redirect(url_for("dashboard"))

    if donation["status"] != "Accepted":

        conn.close()

        flash("This donation cannot be marked ready.", "warning")

        return redirect(url_for("dashboard"))

    conn.execute("""
        UPDATE donations
        SET status = 'Ready for Pickup'
        WHERE id = ?
    """, (donation_id,))

    conn.commit()
    conn.close()

    flash("Food is now marked as Ready for Pickup!", "success")

    return redirect(url_for("dashboard"))


# RECEIVER CONFIRMS FOOD RECEIVED

@app.route("/donation/<int:donation_id>/received", methods=["POST"])
@login_required("Receiver")
def confirm_received(donation_id):

    conn = get_db_connection()

    donation = conn.execute("""
        SELECT * FROM donations
        WHERE id = ?
    """, (donation_id,)).fetchone()

    if not donation or donation["receiver_id"] != session["user_id"]:

        conn.close()

        flash("Donation not found.", "danger")

        return redirect(url_for("dashboard"))

    if donation["status"] != "Ready for Pickup":

        conn.close()

        flash("The donor has not marked this food ready for pickup yet.", "warning")

        return redirect(url_for("dashboard"))

    conn.execute("""
        UPDATE donations
        SET status = 'Received'
        WHERE id = ?
    """, (donation_id,))

    conn.commit()
    conn.close()

    return render_template("completed.html")


# DONOR CANCELS DONATION

@app.route("/donation/<int:donation_id>/cancel", methods=["POST"])
@login_required("Donor")
def cancel_donation(donation_id):

    conn = get_db_connection()

    donation = conn.execute("""
        SELECT * FROM donations
        WHERE id = ?
    """, (donation_id,)).fetchone()

    if not donation or donation["donor_id"] != session["user_id"]:

        conn.close()

        flash("Donation not found.", "danger")

        return redirect(url_for("dashboard"))

    if donation["status"] not in ["Available", "Accepted"]:

        conn.close()

        flash("This donation cannot be cancelled now.", "warning")

        return redirect(url_for("dashboard"))

    conn.execute("""
        UPDATE donations
        SET status = 'Cancelled'
        WHERE id = ?
    """, (donation_id,))

    conn.commit()
    conn.close()

    flash("Donation cancelled successfully.", "info")

    return redirect(url_for("dashboard"))


# START APPLICATION

init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
