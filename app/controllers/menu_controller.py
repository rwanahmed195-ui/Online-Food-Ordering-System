"""Menu module: REQ-5 view, REQ-6 filter (customer); REQ-15..18 add/edit/delete/toggle (admin)."""
import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from werkzeug.utils import secure_filename
from app.models import db, Category, MenuItem, OrderItem, CartItem
from app.utils import admin_required

menu_bp = Blueprint("menu", __name__)
ALLOWED_IMAGES = {"png", "jpg", "jpeg", "gif", "webp"}


@menu_bp.route("/menu")
def index():
    category_id = request.args.get("category", type=int)
    if category_id and not db.session.get(Category, category_id):
        category_id = None                         # unknown category: show everything
    query = MenuItem.query.filter_by(is_available=True)
    if category_id:
        query = query.filter_by(category_id=category_id)
    return render_template("menu/index.html", items=query.all(),
                           categories=Category.query.all(), selected=category_id)


# ---------------- Admin: menu management ----------------
def _save_image(file):
    """Returns (file name, None) or (None, error message). An empty upload is allowed."""
    if file is None or not file.filename:
        return None, None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_IMAGES:
        return None, "Image must be PNG, JPG, GIF or WEBP."
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    file.save(os.path.join(folder, name))
    return name, None


def _read_item_form():
    """Returns (data, error). data has name, category_id, price, description (+ image if uploaded)."""
    name = request.form.get("name", "").strip()
    if not name:
        return None, "Item name is required."
    category_id = request.form.get("category_id", type=int)
    if not category_id or not db.session.get(Category, category_id):
        return None, "Choose a valid category."
    try:
        price = float(request.form.get("price", ""))
    except ValueError:
        return None, "Price must be a number."
    if price <= 0:
        return None, "Price must be greater than 0."
    image, error = _save_image(request.files.get("image"))
    if error:
        return None, error
    data = dict(name=name, category_id=category_id, price=price,
                description=request.form.get("description", "").strip())
    if image:
        data["image"] = image
    return data, None


@menu_bp.route("/admin/menu")
@admin_required
def admin_list():
    return render_template("menu/admin_list.html", items=MenuItem.query.all())


@menu_bp.route("/admin/menu/add", methods=["GET", "POST"])
@admin_required
def add_item():
    if request.method == "POST":
        data, error = _read_item_form()
        if error:
            flash(error, "danger")
        else:
            db.session.add(MenuItem(**data))
            db.session.commit()
            flash("Menu item added.", "success")
            return redirect(url_for("menu.admin_list"))
    return render_template("menu/form.html", item=None, categories=Category.query.all())


@menu_bp.route("/admin/menu/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_item(item_id):
    item = db.get_or_404(MenuItem, item_id)
    if request.method == "POST":
        data, error = _read_item_form()
        if error:
            flash(error, "danger")
        else:
            for key, value in data.items():
                setattr(item, key, value)
            db.session.commit()
            flash("Menu item updated.", "success")
            return redirect(url_for("menu.admin_list"))
    return render_template("menu/form.html", item=item, categories=Category.query.all())


@menu_bp.route("/admin/menu/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete_item(item_id):
    item = db.get_or_404(MenuItem, item_id)
    if OrderItem.query.filter_by(menuitem_id=item_id).first():          # BR-8
        flash("This item is part of existing orders. Disable it instead of deleting it.", "warning")
        return redirect(url_for("menu.admin_list"))
    CartItem.query.filter_by(menuitem_id=item_id).delete()
    db.session.delete(item)
    db.session.commit()
    flash("Menu item deleted.", "info")
    return redirect(url_for("menu.admin_list"))


@menu_bp.route("/admin/menu/<int:item_id>/toggle", methods=["POST"])
@admin_required
def toggle_item(item_id):
    item = db.get_or_404(MenuItem, item_id)
    item.is_available = not item.is_available
    db.session.commit()
    flash(f"{item.name} is now " + ("enabled." if item.is_available else "disabled."), "info")
    return redirect(url_for("menu.admin_list"))
