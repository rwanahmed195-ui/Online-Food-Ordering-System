"""Contact module: REQ-13 send a message through the Contact Us form."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, ContactMessage
from app.utils import current_user

contact_bp = Blueprint("contact", __name__)


@contact_bp.route("/contact", methods=["GET", "POST"])
def contact():
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        if not all([name, email, message]):
            flash("Name, email and message are required.", "danger")
        elif "@" not in email:
            flash("Enter a valid email.", "danger")
        else:
            db.session.add(ContactMessage(name=name, email=email, message=message,
                                      user_id=user.id if user else None))
            db.session.commit()
            flash("Your message was sent. Thank you!", "success")
            return redirect(url_for("contact.contact"))
    return render_template("contact/contact.html", user=user)
