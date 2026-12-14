from app.models import db


class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    items = db.relationship("MenuItem", backref="category", lazy=True)


class MenuItem(db.Model):
    __tablename__ = "menu_items"
    __table_args__ = (db.CheckConstraint("price > 0", name="ck_menu_price"),)
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(255), nullable=False, default="")
    is_available = db.Column(db.Boolean, nullable=False, default=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
