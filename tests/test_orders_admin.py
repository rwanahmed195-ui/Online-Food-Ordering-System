"""Tests for the Orders & Admin track: Checkout, My Orders, Admin orders/users, Contact (REQ-10..13, 19..21)."""
import unittest
from app import create_app
from app.models import db, User, Category, MenuItem, Cart, CartItem, Order, OrderItem, ContactMessage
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
        self.burger = MenuItem(name="Burger", price=90, category_id=cat.id)
        admin = User(name="Admin", email="admin@food.com", phone="1", address="x", role="Admin")
        admin.set_password("admin123")
        mona = User(name="Mona", email="mona@mail.com", phone="0100", address="Giza")
        mona.set_password("secret1")
        db.session.add_all([self.burger, admin, mona])
        db.session.commit()
        self.mona_id = mona.id

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login(self, email="mona@mail.com", password="secret1"):
        return self.client.post("/login", data=dict(email=email, password=password), follow_redirects=True)

    def fill_cart(self, qty=2):
        cart = Cart.for_user(self.mona_id)
        db.session.add(CartItem(cart_id=cart.id, menuitem_id=self.burger.id, quantity=qty))
        db.session.commit()

    def place(self, **over):
        data = dict(name="Mona", order_type="Delivery", payment_method="Cash", address="Giza", phone="0100")
        data.update(over)
        return self.client.post("/checkout", data=data, follow_redirects=True)


class TestCheckout(BaseCase):
    def setUp(self):
        super().setUp()
        self.login()

    def test_checkout_requires_login(self):
        self.client.get("/logout")
        self.assertIn(b"Please log in", self.client.get("/checkout", follow_redirects=True).data)

    def test_empty_cart_cannot_checkout(self):
        r = self.client.get("/checkout", follow_redirects=True)
        self.assertIn(b"cart is empty", r.data)

    def test_place_order_saves_order_and_items(self):    # REQ-10
        self.fill_cart(2)
        self.place()
        order = Order.query.one()
        self.assertEqual((order.total_price, order.status, order.order_type, order.payment_method,
                          order.customer_name), (180, "Preparing", "Delivery", "Cash", "Mona"))
        item = OrderItem.query.one()
        self.assertEqual((item.menu_item.name, item.quantity, item.price), ("Burger", 2, 90))

    def test_cart_is_emptied_after_order(self):
        self.fill_cart()
        self.place()
        self.assertEqual(CartItem.query.count(), 0)

    def test_confirmation_shown(self):                   # REQ-11
        self.fill_cart()
        r = self.place()
        self.assertIn(b"Order received", r.data)

    def test_pickup_does_not_need_address(self):
        self.fill_cart()
        self.place(order_type="Pickup", address="")
        self.assertEqual(Order.query.one().order_type, "Pickup")

    def test_delivery_needs_address(self):
        self.fill_cart()
        self.place(address="")
        self.assertEqual(Order.query.count(), 0)

    def test_name_required(self):
        self.fill_cart()
        self.place(name="")
        self.assertEqual(Order.query.count(), 0)

    def test_phone_required(self):
        self.fill_cart()
        self.place(phone="")
        self.assertEqual(Order.query.count(), 0)

    def test_invalid_payment_or_type_rejected(self):
        self.fill_cart()
        self.place(payment_method="Bitcoin")
        self.place(order_type="Teleport")
        self.assertEqual(Order.query.count(), 0)

    def test_my_orders_lists_status(self):               # REQ-12
        self.fill_cart()
        self.place()
        r = self.client.get("/orders")
        self.assertIn(b"Preparing", r.data)
        self.assertIn(b"180.00", r.data)

    def test_user_sees_only_own_orders(self):
        self.fill_cart()
        self.place()
        self.client.get("/logout")
        other = User(name="Sara", email="sara@mail.com", phone="1", address="x")
        other.set_password("secret1")
        db.session.add(other)
        db.session.commit()
        self.login("sara@mail.com")
        self.assertNotIn(b"180.00", self.client.get("/orders").data)

    def test_cannot_open_someone_elses_confirmation(self):
        self.fill_cart()
        self.place()
        oid = Order.query.one().id
        self.client.get("/logout")
        other = User(name="Sara", email="sara@mail.com", phone="1", address="x")
        other.set_password("secret1")
        db.session.add(other)
        db.session.commit()
        self.login("sara@mail.com")
        r = self.client.get(f"/orders/{oid}/confirmation", follow_redirects=True)
        self.assertNotIn(b"Order received", r.data)


class TestAdmin(BaseCase):
    def make_order(self):
        o = Order(user_id=self.mona_id, customer_name="Mona", address="Giza", phone="1",
                  order_type="Delivery", payment_method="Card", total_price=250, status="Preparing")
        db.session.add(o)
        db.session.commit()
        return o

    def test_admin_orders_blocked_for_customer(self):    # REQ-14
        self.login()
        self.assertEqual(self.client.get("/admin/orders").status_code, 403)
        self.assertEqual(self.client.get("/admin/users").status_code, 403)

    def test_admin_orders_need_login(self):
        self.assertIn(b"Please log in", self.client.get("/admin/orders", follow_redirects=True).data)

    def test_admin_views_all_orders(self):               # REQ-19
        self.make_order()
        self.login("admin@food.com", "admin123")
        r = self.client.get("/admin/orders")
        self.assertIn(b"Mona", r.data); self.assertIn(b"250.00", r.data); self.assertIn(b"Card", r.data)

    def test_admin_updates_status(self):                 # REQ-20
        o = self.make_order()
        self.login("admin@food.com", "admin123")
        for status in ("Out for Delivery", "Delivered"):
            self.client.post(f"/admin/orders/{o.id}/status", data=dict(status=status))
            db.session.refresh(o)
            self.assertEqual(o.status, status)

    def test_admin_invalid_status_rejected(self):
        o = self.make_order()
        self.login("admin@food.com", "admin123")
        self.client.post(f"/admin/orders/{o.id}/status", data=dict(status="Flying"))
        db.session.refresh(o)
        self.assertEqual(o.status, "Preparing")

    def test_customer_cannot_update_status(self):
        o = self.make_order()
        self.login()
        self.assertEqual(self.client.post(f"/admin/orders/{o.id}/status",
                                          data=dict(status="Delivered")).status_code, 403)

    def test_customer_sees_new_status(self):             # status tracking end to end
        o = self.make_order()
        self.login("admin@food.com", "admin123")
        self.client.post(f"/admin/orders/{o.id}/status", data=dict(status="Out for Delivery"))
        self.client.get("/logout")
        self.login()
        self.assertIn(b"Out for Delivery", self.client.get("/orders").data)

    def test_admin_views_users(self):                    # REQ-21
        self.login("admin@food.com", "admin123")
        r = self.client.get("/admin/users")
        self.assertIn(b"mona@mail.com", r.data)


class TestContact(BaseCase):
    def send(self, **over):
        data = dict(name="Mona", email="mona@mail.com", message="Where is my order?")
        data.update(over)
        return self.client.post("/contact", data=data, follow_redirects=True)

    def test_send_message_saved(self):                   # REQ-13
        r = self.send()
        self.assertIn(b"message was sent", r.data)
        self.assertEqual(ContactMessage.query.one().message, "Where is my order?")

    def test_works_without_login(self):
        self.assertEqual(self.client.get("/contact").status_code, 200)

    def test_logged_in_sender_is_linked_to_user(self):
        self.login()
        self.send()
        self.assertEqual(ContactMessage.query.one().user_id, self.mona_id)

    def test_empty_fields_rejected(self):
        for field in ("name", "email", "message"):
            self.send(**{field: ""})
        self.assertEqual(ContactMessage.query.count(), 0)

    def test_invalid_email_rejected(self):
        self.send(email="mona.mail.com")
        self.assertEqual(ContactMessage.query.count(), 0)


if __name__ == "__main__":
    unittest.main()
