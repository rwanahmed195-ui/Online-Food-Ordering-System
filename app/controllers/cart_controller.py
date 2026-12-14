"""Shopping cart module: REQ-7 add, REQ-8 change/remove, REQ-9 total (BR-1, BR-7, BR-9)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.models import db, MenuItem, Cart, CartItem
from app.utils import current_user, login_required

cart_bp = Blueprint("cart", __name__)
MAX_QUANTITY = 99


def _my_line(line_id):
    line = db.get_or_404(CartItem, line_id)
    return line if line.cart.user_id == current_user().id else None


@cart_bp.route("/cart")
@login_required
def view_cart():
    cart = Cart.for_user(current_user().id)
    for line in list(cart.items):                 # BR-1: a disabled item leaves the cart
        if not line.menu_item.is_available:
            db.session.delete(line)
    db.session.commit()
    items = list(cart.items)
    return render_template("cart/view.html", items=items, total=CartItem.total_for(items))


@cart_bp.route("/cart/add/<int:item_id>", methods=["POST"])
@login_required
def add_to_cart(item_id):
    menu_item = db.get_or_404(MenuItem, item_id)
    if not menu_item.is_available:
        flash("This item is not available now.", "danger")
        return redirect(url_for("menu.index"))
    cart = Cart.for_user(current_user().id)
    line = CartItem.query.filter_by(cart_id=cart.id, menuitem_id=item_id).first()
    if line and line.quantity >= MAX_QUANTITY:
        flash(f"The maximum quantity is {MAX_QUANTITY}.", "warning")
    elif line:
        line.quantity += 1
        db.session.commit()
        flash("Added to your cart.", "success")
    else:
        db.session.add(CartItem(cart_id=cart.id, menuitem_id=item_id, quantity=1))
        db.session.commit()
        flash("Added to your cart.", "success")
    return redirect(request.referrer or url_for("menu.index"))


@cart_bp.route("/cart/update/<int:line_id>", methods=["POST"])
@login_required
def update_quantity(line_id):
    line = _my_line(line_id)
    if line is None:
        return redirect(url_for("cart.view_cart"))
    quantity = request.form.get("quantity", type=int)
    if quantity is None or quantity < 0 or quantity > MAX_QUANTITY:
        flash(f"Quantity must be a number from 0 to {MAX_QUANTITY}.", "danger")
    elif quantity == 0:                           # BR-7: 0 removes the item
        db.session.delete(line)
        db.session.commit()
    else:
        line.quantity = quantity
        db.session.commit()
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/cart/remove/<int:line_id>", methods=["POST"])
@login_required
def remove_item(line_id):
    line = _my_line(line_id)
    if line is not None:
        db.session.delete(line)
        db.session.commit()
        flash("Item removed.", "info")
    return redirect(url_for("cart.view_cart"))
