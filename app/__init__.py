from flask import Flask, render_template
from config import Config
from sqlalchemy import event
from sqlalchemy.engine import Engine
from app.models import db


@event.listens_for(Engine, "connect")
def _sqlite_foreign_keys(dbapi_connection, _record):
    """SQLite ignores foreign keys unless this is switched on (needed for CASCADE / RESTRICT)."""
    try:
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()
    except Exception:
        pass


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)

    # Controllers (one blueprint per module)
    from app.controllers.auth_controller import auth_bp
    from app.controllers.menu_controller import menu_bp
    from app.controllers.cart_controller import cart_bp
    from app.controllers.order_controller import order_bp
    from app.controllers.admin_controller import admin_bp
    from app.controllers.contact_controller import contact_bp

    for bp in (auth_bp, menu_bp, cart_bp, order_bp, admin_bp, contact_bp):
        app.register_blueprint(bp)

    from app.utils import current_user
    app.jinja_env.globals["current_user"] = current_user

    from flask import session
    from app.models import Cart

    @app.context_processor
    def cart_badge():
        """Number of pieces in the cart, shown as a badge in the top bar."""
        uid = session.get("user_id")
        cart = Cart.query.filter_by(user_id=uid).first() if uid else None
        return {"cart_count": sum(i.quantity for i in cart.items) if cart else 0}

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    @app.route("/")
    def home():
        return render_template("home.html")

    with app.app_context():
        db.create_all()
    return app
