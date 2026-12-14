"""Order module: REQ-10 checkout/place order, REQ-11 confirmation, REQ-12 view my orders & status."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, Order, OrderItem, Cart, CartItem
from app.utils import current_user, login_required

order_bp = Blueprint("orders", __name__)

ORDER_TYPES = ("Delivery", "Pickup")
PAYMENT_METHODS = ("Cash", "Card")


@order_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    user = current_user()
    cart = list(Cart.for_user(user.id).items)
    if not cart:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("menu.index"))
    total = CartItem.total_for(cart)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        order_type = request.form.get("order_type", "")
        payment = request.form.get("payment_method", "")
        address = request.form.get("address", "").strip()
        phone = request.form.get("phone", "").strip()

        if order_type not in ORDER_TYPES or payment not in PAYMENT_METHODS:
            flash("Choose the order type and the payment method.", "danger")
        elif not name or not phone or (order_type == "Delivery" and not address):
            flash("Name, phone and (for delivery) address are required.", "danger")
        else:
            order = Order(user_id=user.id, customer_name=name, phone=phone,
                          address=address or "Pickup from restaurant",
                          order_type=order_type, payment_method=payment,
                          total_price=total, status="Preparing")
            db.session.add(order)
            db.session.flush()
            for line in cart:                       # copy cart lines into the order
                db.session.add(OrderItem(order_id=order.id, menuitem_id=line.menuitem_id,
                                         price=line.menu_item.price, quantity=line.quantity))
                db.session.delete(line)             # empty the cart
            db.session.commit()
            return redirect(url_for("orders.confirmation", order_id=order.id))

    return render_template("orders/checkout.html", items=cart, total=total, user=user,
                           order_types=ORDER_TYPES, payment_methods=PAYMENT_METHODS)


@order_bp.route("/orders/<int:order_id>/confirmation")
@login_required
def confirmation(order_id):
    order = db.get_or_404(Order, order_id)
    if order.user_id != current_user().id:
        return redirect(url_for("orders.my_orders"))
    return render_template("orders/confirmation.html", order=order)


@order_bp.route("/orders")
@login_required
def my_orders():
    orders = (Order.query.filter_by(user_id=current_user().id)
              .order_by(Order.created_at.desc()).all())
    return render_template("orders/my_orders.html", orders=orders)
