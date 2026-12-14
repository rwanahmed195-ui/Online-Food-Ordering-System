from datetime import datetime
from app.models import db

ORDER_STATUSES = ["Preparing", "Out for Delivery", "Delivered"]


class Order(db.Model):
    __tablename__ = "orders"
    __table_args__ = (
        db.CheckConstraint("order_type IN ('Delivery', 'Pickup')", name="ck_order_type"),
        db.CheckConstraint("payment_method IN ('Cash', 'Card')", name="ck_order_payment"),
        db.CheckConstraint("status IN ('Preparing', 'Out for Delivery', 'Delivered')", name="ck_order_status"),
    )
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    order_type = db.Column(db.String(10), nullable=False)       # Delivery / Pickup
    payment_method = db.Column(db.String(10), nullable=False)   # Cash / Card
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Preparing")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    user = db.relationship("User")
    items = db.relationship("OrderItem", backref="order", lazy=True)


class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)                  # price at the time of the order
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    menuitem_id = db.Column(db.Integer, db.ForeignKey("menu_items.id", ondelete="RESTRICT"), nullable=False)  # BR-8
    menu_item = db.relationship("MenuItem")
