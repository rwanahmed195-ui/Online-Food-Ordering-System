from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from app.models.user import User            # noqa: E402,F401
from app.models.menu import Category, MenuItem  # noqa: E402,F401
from app.models.cart import Cart, CartItem        # noqa: E402,F401
from app.models.order import Order, OrderItem   # noqa: E402,F401
from app.models.message import ContactMessage   # noqa: E402,F401
