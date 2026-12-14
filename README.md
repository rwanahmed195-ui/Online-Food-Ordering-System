# Online Food Ordering (Flask + SQLite, MVC)

    pip install -r requirements.txt
    python seed.py        # admin@food.com / admin123 + sample menu (Margherita Pizza, Cola, ...)
    python run.py         # http://127.0.0.1:5000
    python -m unittest discover -v     # 79 tests

Delete food_ordering.db / the instance folder before seed.py if you had an older version.
Structure: app/models (Model), app/controllers (Controller), app/templates (View).
Customer & Menu: auth_controller, menu_controller, cart_controller -> tests/test_customer_menu.py
Orders & Admin:  order_controller, admin_controller, contact_controller -> tests/test_orders_admin.py
