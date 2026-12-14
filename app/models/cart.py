from app.models import db


class Cart(db.Model):
    """BR-9: every customer has exactly one cart."""
    __tablename__ = "carts"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    items = db.relationship("CartItem", backref="cart", lazy=True, cascade="all, delete-orphan")

    @staticmethod
    def for_user(user_id):
        cart = Cart.query.filter_by(user_id=user_id).first()
        if cart is None:
            cart = Cart(user_id=user_id)
            db.session.add(cart)
            db.session.commit()
        return cart

    @property
    def total(self):
        return CartItem.total_for(self.items)


class CartItem(db.Model):
    __tablename__ = "cart_items"
    __table_args__ = (db.CheckConstraint("quantity > 0 AND quantity <= 99", name="ck_cart_quantity"),)
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    cart_id = db.Column(db.Integer, db.ForeignKey("carts.id", ondelete="CASCADE"), nullable=False)
    menuitem_id = db.Column(db.Integer, db.ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False)
    menu_item = db.relationship("MenuItem")

    @property
    def subtotal(self):
        return self.menu_item.price * self.quantity

    @staticmethod
    def total_for(items):
        return sum(i.subtotal for i in items)
