"""Admin module: REQ-19 view all orders, REQ-20 update order status, REQ-21 view users."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, Order, User
from app.models.order import ORDER_STATUSES
from app.utils import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    return render_template("admin/dashboard.html")


@admin_bp.route("/orders")
@admin_required
def orders():
    all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", orders=all_orders, statuses=ORDER_STATUSES)


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def update_status(order_id):
    order = db.get_or_404(Order, order_id)
    status = request.form.get("status", "")
    if status not in ORDER_STATUSES:
        flash("Invalid status.", "danger")
    else:
        order.status = status
        db.session.commit()
        flash(f"Order #{order.id} is now: {status}.", "success")
    return redirect(url_for("admin.orders"))


@admin_bp.route("/users")
@admin_required
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.id).all())
