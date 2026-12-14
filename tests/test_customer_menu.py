"""Tests for the Customer & Menu track: Authentication, Menu, Cart (REQ-1..9, 14..18)."""
import unittest
from app import create_app
from app.models import db, User, Category, MenuItem, Cart, CartItem, Order, OrderItem
from config import TestingConfig


class BaseCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        cat = Category(name="Burgers")
        db.session.add(cat)
        db.session.flush()
        self.cat_id = cat.id
        self.burger = MenuItem(name="Burger", price=90, category_id=cat.id)
        self.pizza_cat = Category(name="Pizza")
        db.session.add_all([self.burger, self.pizza_cat])
        db.session.flush()
        self.pizza = MenuItem(name="Pizza", price=120, category_id=self.pizza_cat.id)
        admin = User(name="Admin", email="admin@food.com", phone="1", address="x", role="Admin")
        admin.set_password("admin123")
        db.session.add_all([self.pizza, admin])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def register(self, email="mona@mail.com", password="secret1", name="Mona"):
        return self.client.post("/register", data=dict(
            name=name, email=email, password=password, phone="01012345678", address="Giza"),
            follow_redirects=True)

    def login(self, email="mona@mail.com", password="secret1"):
        return self.client.post("/login", data=dict(email=email, password=password),
                                follow_redirects=True)


class TestAuth(BaseCase):
    def test_register_valid(self):                       # REQ-1
        self.register()
        self.assertIsNotNone(User.query.filter_by(email="mona@mail.com").first())

    def test_register_duplicate_email(self):
        self.register(); self.register()
        self.assertEqual(User.query.filter_by(email="mona@mail.com").count(), 1)

    def test_register_short_password(self):
        r = self.register(password="123")
        self.assertIn(b"at least 6", r.data)
        self.assertIsNone(User.query.filter_by(email="mona@mail.com").first())

    def test_register_invalid_phone(self):               # BR-10
        for bad in ("0101234abcd", "123456789", "1234567890123456"):
            self.client.post("/register", data=dict(name="X", email="x@x.com", password="secret1",
                                                    phone=bad, address="Giza"))
        self.assertIsNone(User.query.filter_by(email="x@x.com").first())

    def test_register_phone_boundaries(self):            # BR-10 BVA: 10 and 15 digits are valid
        for i, ok in enumerate(("0123456789", "012345678901234")):
            self.client.post("/register", data=dict(name="X", email=f"x{i}@x.com", password="secret1",
                                                    phone=ok, address="Giza"))
        self.assertEqual(User.query.filter_by(role="Customer").count(), 2)

    def test_register_invalid_email(self):
        self.register(email="mona.mail.com")
        self.assertEqual(User.query.filter_by(role="Customer").count(), 0)

    def test_password_is_hashed(self):
        self.register()
        self.assertNotEqual(User.query.filter_by(email="mona@mail.com").first().password_hash, "secret1")

    def test_login_valid(self):                          # REQ-2
        self.register()
        self.assertIn(b"Welcome, Mona", self.login().data)

    def test_login_wrong_password(self):
        self.register()
        self.assertIn(b"Wrong email or password", self.login(password="bad").data)

    def test_login_unknown_user(self):
        self.assertIn(b"Wrong email or password", self.login(email="x@x.com").data)

    def test_logout(self):                               # REQ-3
        self.register(); self.login()
        self.client.get("/logout")
        r = self.client.get("/cart", follow_redirects=True)
        self.assertIn(b"Please log in", r.data)

    def test_edit_profile(self):                         # REQ-4
        self.register(); self.login()
        self.client.post("/profile", data=dict(name="Mona Ali", phone="01112223334", address="Cairo"))
        u = User.query.filter_by(email="mona@mail.com").first()
        self.assertEqual((u.name, u.phone, u.address), ("Mona Ali", "01112223334", "Cairo"))

    def test_profile_requires_login(self):
        r = self.client.get("/profile", follow_redirects=True)
        self.assertIn(b"Please log in", r.data)


class TestMenu(BaseCase):
    def test_view_menu_shows_items(self):                # REQ-5
        r = self.client.get("/menu")
        self.assertIn(b"Burger", r.data); self.assertIn(b"Pizza", r.data)

    def test_filter_by_category(self):                   # REQ-6
        r = self.client.get(f"/menu?category={self.cat_id}")
        self.assertIn(b"Burger", r.data)
        self.assertNotIn(b"120.00", r.data)

    def test_disabled_item_hidden_from_customer(self):   # REQ-18
        self.burger.is_available = False
        db.session.commit()
        self.assertNotIn(b"90.00", self.client.get("/menu").data)

    def _admin(self):
        self.login("admin@food.com", "admin123")

    def test_admin_pages_blocked_for_customer(self):     # REQ-14
        self.register(); self.login()
        self.assertEqual(self.client.get("/admin/menu").status_code, 403)

    def test_admin_pages_need_login(self):
        r = self.client.get("/admin/menu", follow_redirects=True)
        self.assertIn(b"Please log in", r.data)

    def test_admin_add_item(self):                       # REQ-15
        self._admin()
        self.client.post("/admin/menu/add", data=dict(
            name="Fries", category_id=self.cat_id, price="30", description="", image_url=""))
        self.assertIsNotNone(MenuItem.query.filter_by(name="Fries").first())

    def test_admin_add_item_invalid_price(self):
        self._admin()
        for bad in ("0", "-5", "abc", ""):
            self.client.post("/admin/menu/add", data=dict(
                name="Bad", category_id=self.cat_id, price=bad))
        self.assertIsNone(MenuItem.query.filter_by(name="Bad").first())

    def test_admin_edit_item(self):                      # REQ-16
        self._admin()
        self.client.post(f"/admin/menu/{self.burger.id}/edit", data=dict(
            name="Big Burger", category_id=self.cat_id, price="100"))
        db.session.refresh(self.burger)
        self.assertEqual((self.burger.name, self.burger.price), ("Big Burger", 100))

    def test_admin_delete_item(self):                    # REQ-17
        self._admin()
        item_id = self.burger.id
        self.client.post(f"/admin/menu/{item_id}/delete")
        self.assertIsNone(db.session.get(MenuItem, item_id))

    def test_admin_cannot_delete_item_in_an_order(self):
        self._admin()
        mona = User(name="M", email="m@m.com", phone="1", address="x")
        mona.set_password("secret1")
        db.session.add(mona)
        db.session.flush()
        order = Order(user_id=mona.id, customer_name="M", phone="1", address="x",
                      order_type="Pickup", payment_method="Cash", total_price=90)
        db.session.add(order)
        db.session.flush()
        db.session.add(OrderItem(order_id=order.id, menuitem_id=self.burger.id, quantity=1, price=90))
        db.session.commit()
        item_id = self.burger.id
        r = self.client.post(f"/admin/menu/{item_id}/delete", follow_redirects=True)
        self.assertIn(b"Disable it instead", r.data)
        self.assertIsNotNone(db.session.get(MenuItem, item_id))

    def test_admin_toggle_item(self):                    # REQ-18
        self._admin()
        self.client.post(f"/admin/menu/{self.burger.id}/toggle")
        db.session.refresh(self.burger)
        self.assertFalse(self.burger.is_available)


class TestCart(BaseCase):
    def setUp(self):
        super().setUp()
        self.register(); self.login()
        self.uid = User.query.filter_by(email="mona@mail.com").first().id

    def lines(self):
        return list(Cart.for_user(self.uid).items)

    def test_add_item(self):                             # REQ-7
        self.client.post(f"/cart/add/{self.burger.id}")
        self.assertEqual(len(self.lines()), 1)

    def test_add_same_item_twice_increases_quantity(self):
        for _ in range(2):
            self.client.post(f"/cart/add/{self.burger.id}")
        self.assertEqual(self.lines()[0].quantity, 2)

    def test_cannot_add_disabled_item(self):
        self.burger.is_available = False
        db.session.commit()
        self.client.post(f"/cart/add/{self.burger.id}")
        self.assertEqual(self.lines(), [])

    def test_add_requires_login(self):
        self.client.get("/logout")
        r = self.client.post(f"/cart/add/{self.burger.id}", follow_redirects=True)
        self.assertIn(b"Please log in", r.data)

    def test_update_quantity(self):                      # REQ-8
        self.client.post(f"/cart/add/{self.burger.id}")
        line = self.lines()[0]
        self.client.post(f"/cart/update/{line.id}", data=dict(quantity="4"))
        db.session.refresh(line)
        self.assertEqual(line.quantity, 4)

    def test_update_quantity_zero_removes(self):
        self.client.post(f"/cart/add/{self.burger.id}")
        self.client.post(f"/cart/update/{self.lines()[0].id}", data=dict(quantity="0"))
        self.assertEqual(self.lines(), [])

    def test_update_quantity_negative_rejected(self):
        self.client.post(f"/cart/add/{self.burger.id}")
        line = self.lines()[0]
        self.client.post(f"/cart/update/{line.id}", data=dict(quantity="-3"))
        db.session.refresh(line)
        self.assertEqual(line.quantity, 1)

    def test_quantity_above_99_rejected(self):          # BR-7
        self.client.post(f"/cart/add/{self.burger.id}")
        line = self.lines()[0]
        self.client.post(f"/cart/update/{line.id}", data=dict(quantity="99"))
        self.client.post(f"/cart/update/{line.id}", data=dict(quantity="100"))
        db.session.refresh(line)
        self.assertEqual(line.quantity, 99)

    def test_disabled_item_leaves_the_cart(self):       # BR-1
        self.client.post(f"/cart/add/{self.burger.id}")
        self.burger.is_available = False
        db.session.commit()
        self.client.get("/cart")
        self.assertEqual(self.lines(), [])

    def test_one_cart_per_customer(self):                # BR-9
        self.client.post(f"/cart/add/{self.burger.id}")
        self.client.post(f"/cart/add/{self.pizza.id}")
        self.assertEqual(Cart.query.filter_by(user_id=self.uid).count(), 1)

    def test_remove_item(self):                          # REQ-8
        self.client.post(f"/cart/add/{self.burger.id}")
        self.client.post(f"/cart/remove/{self.lines()[0].id}")
        self.assertEqual(self.lines(), [])

    def test_total(self):                                # REQ-9
        self.client.post(f"/cart/add/{self.burger.id}")
        self.client.post(f"/cart/add/{self.pizza.id}")
        line = [l for l in self.lines() if l.menuitem_id == self.burger.id][0]
        self.client.post(f"/cart/update/{line.id}", data=dict(quantity="2"))
        self.assertEqual(CartItem.total_for(self.lines()), 2 * 90 + 120)
        self.assertIn(b"300.00", self.client.get("/cart").data)

    def test_empty_cart_total_is_zero(self):
        self.assertEqual(CartItem.total_for(self.lines()), 0)


class TestSrsMessages(BaseCase):
    """Messages and behaviours written in the test cases of the SRS (Appendix D)."""

    def post_register(self, **over):
        data = dict(name="Mona Ali", email="mona@example.com", password="secret1",
                    phone="01012345678", address="Cairo")
        data.update(over)
        return self.client.post("/register", data=data, follow_redirects=True)

    def test_register_success_message(self):
        self.assertIn(b"Account created. You can log in now.", self.post_register().data)

    def test_register_field_messages(self):
        self.assertIn(b"Name is required.", self.post_register(name="").data)
        self.assertIn(b"Enter a valid email address.", self.post_register(email="mona.example.com").data)
        self.assertIn(b"Password must be at least 6 characters.", self.post_register(password="12345").data)
        self.assertIn(b"Phone must contain 10 to 15 digits only.", self.post_register(phone="0101234abcd").data)
        self.assertIn(b"Address is required.", self.post_register(address="").data)

    def test_register_password_boundary(self):
        self.post_register(password="abcdef")
        self.assertEqual(User.query.filter_by(role="Customer").count(), 1)

    def test_duplicate_email_any_case(self):
        self.post_register()
        self.assertIn(b"already registered", self.post_register(email="MONA@Example.com").data)

    def test_logout_returns_to_menu(self):
        self.post_register(); self.login("mona@example.com")
        r = self.client.get("/logout", follow_redirects=True)
        self.assertIn(b"Log in", r.data); self.assertIn(b"Register", r.data)

    def test_profile_messages(self):
        self.post_register(); self.login("mona@example.com")
        r = self.client.post("/profile", data=dict(name="Mona A.", phone="01199999999", address="Giza"),
                             follow_redirects=True)
        self.assertIn(b"Profile updated.", r.data)
        r = self.client.post("/profile", data=dict(name="Mona A.", phone="abc", address="Giza"),
                             follow_redirects=True)
        self.assertIn(b"Phone must contain 10 to 15 digits only.", r.data)

    def test_unknown_category_shows_all_items(self):
        r = self.client.get("/menu?category=999")
        self.assertIn(b"Burger", r.data); self.assertIn(b"Pizza", r.data)

    def test_guest_sees_login_to_order(self):
        r = self.client.get("/menu")
        self.assertIn(b"Log in to order", r.data)
        self.assertNotIn(b"Add to cart", r.data)

    def test_customer_has_no_manage_menu_link_and_gets_403_page(self):
        self.post_register(); self.login("mona@example.com")
        self.assertNotIn(b"Manage menu", self.client.get("/menu").data)
        r = self.client.get("/admin/menu")
        self.assertEqual(r.status_code, 403); self.assertIn(b"Access denied", r.data)

    def test_cart_added_message_and_badge(self):
        self.post_register(); self.login("mona@example.com")
        r = self.client.post(f"/cart/add/{self.burger.id}", follow_redirects=True)
        self.assertIn(b"Added to your cart.", r.data)
        self.client.post(f"/cart/add/{self.burger.id}")
        self.assertIn(b'badge bg-light text-danger">2<', self.client.get("/menu").data)

    def test_cart_empty_page_has_browse_button_and_no_checkout(self):
        self.post_register(); self.login("mona@example.com")
        r = self.client.get("/cart")
        self.assertIn(b"Your cart is empty.", r.data); self.assertIn(b"Browse the menu", r.data)
        self.assertNotIn(b"Checkout", r.data)


class TestAdminMenuMessages(BaseCase):
    def setUp(self):
        super().setUp()
        self.login("admin@food.com", "admin123")

    def add(self, **over):
        data = dict(name="Pepperoni Pizza", category_id=str(self.cat_id), price="140", description="Spicy")
        data.update(over)
        return self.client.post("/admin/menu/add", data=data, follow_redirects=True,
                                content_type="multipart/form-data")

    def test_add_message_and_item(self):
        self.assertIn(b"Menu item added.", self.add().data)
        self.assertIsNotNone(MenuItem.query.filter_by(name="Pepperoni Pizza").first())

    def test_add_error_messages(self):
        self.assertIn(b"Item name is required.", self.add(name="").data)
        self.assertIn(b"Price must be a number.", self.add(price="abc").data)
        self.assertIn(b"Price must be greater than 0.", self.add(price="0").data)
        self.assertIn(b"Price must be greater than 0.", self.add(price="-1").data)
        self.assertIn(b"Choose a valid category.", self.add(category_id="").data)
        self.assertIn(b"Menu item added.", self.add(price="0.01").data)    # BVA minimum

    def test_image_upload_valid_and_invalid(self):
        import io
        png = (io.BytesIO(b"\x89PNG fake"), "pizza.png")
        r = self.add(image=png)
        self.assertIn(b"Menu item added.", r.data)
        item = MenuItem.query.filter_by(name="Pepperoni Pizza").first()
        self.assertTrue(item.image.endswith("pizza.png"))
        r = self.add(name="Bad", image=(io.BytesIO(b"text"), "notes.txt"))
        self.assertIn(b"Image must be PNG, JPG, GIF or WEBP.", r.data)
        self.assertIsNone(MenuItem.query.filter_by(name="Bad").first())

    def test_edit_message_and_invalid_price(self):
        url = f"/admin/menu/{self.burger.id}/edit"
        r = self.client.post(url, data=dict(name="Burger", category_id=str(self.cat_id), price="30"),
                             follow_redirects=True)
        self.assertIn(b"Menu item updated.", r.data)
        r = self.client.post(url, data=dict(name="Burger", category_id=str(self.cat_id), price="abc"),
                             follow_redirects=True)
        self.assertIn(b"Price must be a number.", r.data)
        db.session.refresh(self.burger)
        self.assertEqual(self.burger.price, 30)

    def test_toggle_and_delete_messages(self):
        r = self.client.post(f"/admin/menu/{self.burger.id}/toggle", follow_redirects=True)
        self.assertIn(b"Burger is now disabled.", r.data)
        r = self.client.post(f"/admin/menu/{self.burger.id}/toggle", follow_redirects=True)
        self.assertIn(b"Burger is now enabled.", r.data)
        r = self.client.post(f"/admin/menu/{self.pizza.id}/delete", follow_redirects=True)
        self.assertIn(b"Menu item deleted.", r.data)


if __name__ == "__main__":
    unittest.main()
