"""Authentication module: REQ-1 register, REQ-2 login, REQ-3 logout, REQ-4 profile (BR-10)."""
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, User
from app.utils import current_user, login_required

auth_bp = Blueprint("auth", __name__)
PHONE_RE = re.compile(r"^\d{10,15}$")                       # BR-10
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_ERROR = "Phone must contain 10 to 15 digits only."


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name:
            flash("Name is required.", "danger")
        elif not EMAIL_RE.match(email):
            flash("Enter a valid email address.", "danger")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif not PHONE_RE.match(phone):
            flash(PHONE_ERROR, "danger")
        elif not address:
            flash("Address is required.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("This email is already registered.", "danger")
        else:
            user = User(name=name, email=email, phone=phone, address=address)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Account created. You can log in now.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            flash(f"Welcome, {user.name}!", "success")
            return redirect(url_for("admin.dashboard") if user.is_admin else url_for("menu.index"))
        flash("Wrong email or password.", "danger")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You are logged out.", "info")
    return redirect(url_for("menu.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        if not name:
            flash("Name is required.", "danger")
        elif not PHONE_RE.match(phone):
            flash(PHONE_ERROR, "danger")
        elif not address:
            flash("Address is required.", "danger")
        else:
            user.name, user.phone, user.address = name, phone, address
            db.session.commit()
            flash("Profile updated.", "success")
    return render_template("auth/profile.html", user=user)
