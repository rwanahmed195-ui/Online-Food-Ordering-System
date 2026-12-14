"""Run once:  python seed.py   -> creates an admin account and sample menu."""
from app import create_app
from app.models import db, User, Category, MenuItem

app = create_app()
with app.app_context():
    if not User.query.filter_by(email="admin@food.com").first():
        admin = User(name="Admin", email="admin@food.com", phone="01000000000",
                     address="Cairo", role="Admin")
        admin.set_password("admin123")
        db.session.add(admin)

    if not Category.query.first():
        cats = {n: Category(name=n) for n in ("Burgers", "Pizza", "Drinks", "Desserts")}
        db.session.add_all(cats.values())
        db.session.flush()
        db.session.add_all([
            MenuItem(name="Classic Burger", description="Beef, cheese, lettuce", price=90, category_id=cats["Burgers"].id),
            MenuItem(name="Chicken Burger", description="Crispy chicken, mayo", price=80, category_id=cats["Burgers"].id),
            MenuItem(name="Margherita Pizza", description="Tomato, mozzarella", price=120, category_id=cats["Pizza"].id),
            MenuItem(name="Pepperoni Pizza", description="Pepperoni, cheese", price=150, category_id=cats["Pizza"].id),
            MenuItem(name="Cola", description="Cold can", price=25, category_id=cats["Drinks"].id),
            MenuItem(name="Chocolate Cake", description="Slice", price=55, category_id=cats["Desserts"].id),
        ])
    db.session.commit()
    print("Seeded. Admin login: admin@food.com / admin123")
