
import os
import sqlite3
import json
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash


# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-demo-secret"
)

DB = os.path.join(
    os.path.dirname(__file__),
    "cravedash.db"
)


# ==========================================
# ORDER STATUS TRANSITIONS
# ==========================================

TRANSITIONS = {
    "Pending": "Confirmed",
    "Confirmed": "Preparing",
    "Preparing": "Out for delivery",
    "Out for delivery": "Delivered"
}


# ==========================================
# PRICING STRATEGY
# ==========================================

class StandardPrice:

    def discount(self, subtotal):
        return 0


class Fresh10Price:

    def discount(self, subtotal):
        return round(subtotal * 0.10, 2)


def pricing(code):
    if code == "FRESH10":
        return Fresh10Price()

    return StandardPrice()


# ==========================================
# DATABASE CONNECTION
# ==========================================

def connect():

    connection = sqlite3.connect(DB)

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# DATABASE SETUP
# ==========================================

def setup():

    with connect() as c:

        c.executescript("""

        CREATE TABLE IF NOT EXISTS restaurants(
            id INTEGER PRIMARY KEY,
            name TEXT,
            cuisine TEXT,
            rating REAL,
            delivery TEXT,
            fee REAL,
            category TEXT,
            image TEXT,
            badge TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS menu(
            id INTEGER PRIMARY KEY,
            restaurant_id INTEGER,
            name TEXT,
            description TEXT,
            price REAL,
            image TEXT,
            FOREIGN KEY(restaurant_id)
            REFERENCES restaurants(id)
        );

        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created TEXT
        );

        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT,
            phone TEXT,
            address TEXT,
            restaurant_id INTEGER,
            items TEXT,
            subtotal REAL,
            discount REAL,
            fee REAL,
            total REAL,
            promo TEXT,
            status TEXT,
            payment TEXT,
            created TEXT,
            user_id INTEGER
        );

        """)

        # Upgrade an older database if required.

        columns = [
            row["name"]
            for row in c.execute(
                "PRAGMA table_info(orders)"
            ).fetchall()
        ]

        if "user_id" not in columns:

            c.execute(
                "ALTER TABLE orders ADD COLUMN user_id INTEGER"
            )

        # Insert restaurants only if the table is empty.

        restaurant_count = c.execute(
            "SELECT COUNT(*) FROM restaurants"
        ).fetchone()[0]

        if restaurant_count == 0:

            restaurants = [

                (
                    "McDonald's",
                    "Burgers · Fast food",
                    4.5,
                    "20–30 min",
                    25,
                    "Burgers",
                    "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=1000&q=85",
                    "BEST SELLER",
                    "Burgers, fries and quick bites."
                ),

                (
                    "Domino's Pizza",
                    "Pizza · Italian",
                    4.4,
                    "25–35 min",
                    30,
                    "Pizza",
                    "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=1000&q=85",
                    "POPULAR",
                    "Freshly baked pizzas and sides."
                ),

                (
                    "KFC",
                    "Chicken · Fast food",
                    4.6,
                    "25–35 min",
                    25,
                    "Chicken",
                    "https://images.unsplash.com/photo-1626645738196-c2a7c87a8f58?auto=format&fit=crop&w=1000&q=85",
                    "TOP RATED",
                    "Crispy chicken favourites and combos."
                ),

                (
                    "Subway",
                    "Healthy · Sandwiches",
                    4.3,
                    "15–25 min",
                    20,
                    "Healthy",
                    "https://images.unsplash.com/photo-1553909489-cd47e0ef937f?auto=format&fit=crop&w=1000&q=85",
                    "FRESH PICK",
                    "Fresh subs, salads and wraps."
                ),

                (
                    "Starbucks",
                    "Coffee · Bakery",
                    4.5,
                    "15–25 min",
                    20,
                    "Coffee",
                    "https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=1000&q=85",
                    "COFFEE TIME",
                    "Coffee, cold drinks and bakery treats."
                ),

                (
                    "Taco Bell",
                    "Mexican · Tex-Mex",
                    4.2,
                    "20–30 min",
                    25,
                    "Mexican",
                    "https://images.unsplash.com/photo-1551504734-5ee1c4a1479b?auto=format&fit=crop&w=1000&q=85",
                    "NEW HERE",
                    "Tacos, burritos and bold flavours."
                )

            ]

            c.executemany("""

                INSERT INTO restaurants
                (name, cuisine, rating, delivery, fee,
                 category, image, badge, description)

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            """, restaurants)

            # MENU ITEMS

            menu_items = [

                (1, "Big Mac",
                 "Two beef patties, lettuce, cheese and signature sauce.",
                 249,
                 "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=700&q=80"),

                (1, "McChicken Burger",
                 "Crispy chicken patty with fresh lettuce.",
                 179,
                 "https://images.unsplash.com/photo-1606755962773-d324e0a13086?auto=format&fit=crop&w=700&q=80"),

                (1, "French Fries",
                 "Golden crispy salted fries.",
                 99,
                 "https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=700&q=80"),

                (2, "Margherita Pizza",
                 "Classic cheese, tomato and basil.",
                 249,
                 "https://images.unsplash.com/photo-1579751626657-72bc17010498?auto=format&fit=crop&w=700&q=80"),

                (2, "Farmhouse Pizza",
                 "Fresh vegetables and cheese.",
                 399,
                 "https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=700&q=80"),

                (2, "Garlic Bread",
                 "Toasted bread with garlic butter.",
                 129,
                 "https://images.unsplash.com/photo-1619531040576-f9416740661e?auto=format&fit=crop&w=700&q=80"),

                (3, "Hot & Crispy Chicken",
                 "Crispy seasoned chicken pieces.",
                 299,
                 "https://images.unsplash.com/photo-1626645738196-c2a7c87a8f58?auto=format&fit=crop&w=700&q=80"),

                (3, "Zinger Burger",
                 "Crunchy chicken fillet with toppings.",
                 199,
                 "https://images.unsplash.com/photo-1606755962773-d324e0a13086?auto=format&fit=crop&w=700&q=80"),

                (3, "Popcorn Chicken",
                 "Bite-sized crispy chicken.",
                 169,
                 "https://images.unsplash.com/photo-1562967914-608f82629710?auto=format&fit=crop&w=700&q=80"),

                (4, "Paneer Tikka Sub",
                 "Paneer, vegetables and sauces.",
                 219,
                 "https://images.unsplash.com/photo-1553909489-cd47e0ef937f?auto=format&fit=crop&w=700&q=80"),

                (4, "Veggie Delight",
                 "Fresh sub packed with vegetables.",
                 179,
                 "https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=700&q=80"),

                (4, "Garden Salad",
                 "Fresh greens and seasonal vegetables.",
                 159,
                 "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=700&q=80"),

                (5, "Cappuccino",
                 "Espresso with steamed milk foam.",
                 189,
                 "https://images.unsplash.com/photo-1534778101976-62847782c213?auto=format&fit=crop&w=700&q=80"),

                (5, "Iced Latte",
                 "Chilled espresso with creamy milk.",
                 199,
                 "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=700&q=80"),

                (5, "Chocolate Muffin",
                 "Soft chocolate muffin.",
                 129,
                 "https://images.unsplash.com/photo-1607958996333-41aef7caefaa?auto=format&fit=crop&w=700&q=80"),

                (6, "Crunchy Taco",
                 "Seasoned filling in a crispy shell.",
                 149,
                 "https://images.unsplash.com/photo-1551504734-5ee1c4a1479b?auto=format&fit=crop&w=700&q=80"),

                (6, "Bean Burrito",
                 "Beans, rice and salsa in a tortilla.",
                 189,
                 "https://images.unsplash.com/photo-1565299585323-38d6b0865b47?auto=format&fit=crop&w=700&q=80"),

                (6, "Loaded Nachos",
                 "Tortilla chips with cheese and salsa.",
                 169,
                 "https://images.unsplash.com/photo-1513456852971-30c0b8199d4d?auto=format&fit=crop&w=700&q=80")

            ]

            c.executemany("""

                INSERT INTO menu
                (restaurant_id, name, description, price, image)

                VALUES (?, ?, ?, ?, ?)

            """, menu_items)


# Create database and initial data.

setup()


# ==========================================
# CART FUNCTIONS
# ==========================================

def cart():

    return session.get("cart", [])


def count():

    return sum(
        item["qty"]
        for item in cart()
    )


def cart_totals():

    subtotal = sum(
        item["price"] * item["qty"]
        for item in cart()
    )

    discount = pricing(
        session.get("promo", "")
    ).discount(subtotal)

    fee = 0 if not cart() else (
        0 if subtotal >= 499 else 35
    )

    total = subtotal - discount + fee

    return subtotal, discount, fee, total


# ==========================================
# LOGIN REQUIRED DECORATOR
# ==========================================

def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if not session.get("user_id"):

            flash(
                "Please log in to continue.",
                "info"
            )

            return redirect(
                url_for("login", next=request.path)
            )

        return view(*args, **kwargs)

    return wrapped


# ==========================================
# COMMON TEMPLATE DATA
# ==========================================

@app.context_processor
def common():

    user = None

    if session.get("user_id"):

        with connect() as c:

            user = c.execute("""

                SELECT id, name, email
                FROM users
                WHERE id = ?

            """, (session["user_id"],)).fetchone()

    return {
        "cart_count": count(),
        "current_user": user
    }


# ==========================================
# REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if session.get("user_id"):

        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not name or not email or len(password) < 8:

            flash(
                "Enter your name and email, and use a password with at least 8 characters.",
                "error"
            )

            return render_template("register.html")

        try:

            with connect() as c:

                cur = c.execute("""

                    INSERT INTO users
                    (name, email, password_hash, created)

                    VALUES (?, ?, ?, ?)

                """, (
                    name,
                    email,
                    generate_password_hash(password),
                    datetime.now().isoformat(timespec="seconds")
                ))

                saved_cart = session.get("cart", [])
                saved_promo = session.get("promo")

                session.clear()

                session["cart"] = saved_cart

                if saved_promo:
                    session["promo"] = saved_promo

                session["user_id"] = cur.lastrowid

            flash(
                "Your account has been created. Welcome to CraveDash!",
                "success"
            )

            return redirect(url_for("home"))

        except sqlite3.IntegrityError:

            flash(
                "An account with that email already exists. Please log in.",
                "error"
            )

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("user_id"):

        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        with connect() as c:

            user = c.execute("""

                SELECT *
                FROM users
                WHERE email = ?

            """, (email,)).fetchone()

        if user and check_password_hash(
            user["password_hash"],
            password
        ):

            saved_cart = session.get("cart", [])
            saved_promo = session.get("promo")

            session.clear()

            session["cart"] = saved_cart

            if saved_promo:
                session["promo"] = saved_promo

            session["user_id"] = user["id"]

            flash(
                "Welcome back to CraveDash!",
                "success"
            )

            # After login, open the restaurant homepage.

            return redirect(url_for("home"))

        flash(
            "Incorrect email or password.",
            "error"
        )

    return render_template("login.html")


# ==========================================
# LOGOUT
# Supports both GET and POST logout links.
# ==========================================

@app.route("/logout", methods=["GET", "POST"])
def logout():

    session.clear()

    flash(
        "You have been logged out successfully.",
        "success"
    )

    return redirect(url_for("login"))


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
@login_required
def home():

    with connect() as c:

        restaurants = c.execute("""

            SELECT *
            FROM restaurants

            ORDER BY id

        """).fetchall()

    return render_template(
        "index.html",
        restaurants=restaurants
    )


# ==========================================
# RESTAURANT MENU
# ==========================================

@app.route("/restaurant/<int:rid>")
@login_required
def restaurant(rid):

    with connect() as c:

        r = c.execute("""

            SELECT *
            FROM restaurants
            WHERE id = ?

        """, (rid,)).fetchone()

        items = c.execute("""

            SELECT *
            FROM menu
            WHERE restaurant_id = ?

        """, (rid,)).fetchall()

    if not r:

        flash("Restaurant not found.", "error")

        return redirect(url_for("home"))

    return render_template(
        "restaurant.html",
        r=r,
        items=items
    )


# ==========================================
# ADD ITEM TO CART
# ==========================================

@app.post("/add")
@login_required
def add():

    try:

        iid = int(request.form.get("item_id", 0))

    except (ValueError, TypeError):

        flash("Invalid menu item.", "error")

        return redirect(url_for("home"))

    with connect() as c:

        item = c.execute("""

            SELECT
                m.*,
                r.name AS rname

            FROM menu m

            JOIN restaurants r
            ON m.restaurant_id = r.id

            WHERE m.id = ?

        """, (iid,)).fetchone()

    if not item:

        flash("Menu item not found.", "error")

        return redirect(url_for("home"))

    basket = cart()

    # Only one restaurant per cart.

    if basket and basket[0]["rid"] != item["restaurant_id"]:

        basket = []

        flash(
            "Your cart was changed to " + item["rname"] + ".",
            "info"
        )

    old_item = next(
        (x for x in basket if x["id"] == iid),
        None
    )

    if old_item:

        old_item["qty"] += 1

    else:

        basket.append({

            "id": iid,
            "rid": item["restaurant_id"],
            "restaurant": item["rname"],
            "name": item["name"],
            "price": item["price"],
            "image": item["image"],
            "qty": 1

        })

    session["cart"] = basket

    flash(
        item["name"] + " added to cart.",
        "success"
    )

    return redirect(
        request.referrer or url_for("home")
    )


# ==========================================
# VIEW CART AND UPDATE QUANTITY
# ==========================================

@app.route("/cart", methods=["GET", "POST"])
@login_required
def view_cart():

    if request.method == "POST":

        try:

            iid = int(request.form.get("item_id", 0))
            qty = int(request.form.get("qty", 1))

        except (ValueError, TypeError):

            flash("Invalid quantity.", "error")

            return redirect(url_for("view_cart"))

        basket = cart()

        for item in basket:

            if item["id"] == iid:

                if qty <= 0:

                    basket.remove(item)

                    flash(
                        "Item removed from cart.",
                        "info"
                    )

                else:

                    item["qty"] = min(20, qty)

                break

        session["cart"] = basket

        return redirect(url_for("view_cart"))

    subtotal, discount, fee, total = cart_totals()

    return render_template(

        "cart.html",

        items=cart(),

        subtotal=subtotal,

        discount=discount,

        fee=fee,

        total=total,

        promo=session.get("promo", "")

    )


# ==========================================
# APPLY PROMO CODE
# ==========================================

@app.post("/promo")
@login_required
def promo():

    code = request.form.get(
        "code", ""
    ).strip().upper()

    if code == "FRESH10":

        session["promo"] = code

        flash(
            "FRESH10 applied successfully. You received a 10% discount.",
            "success"
        )

    else:

        session.pop("promo", None)

        flash(
            "Invalid promo code. Please try FRESH10.",
            "error"
        )

    return redirect(url_for("view_cart"))


# ==========================================
# CHECKOUT AND PAYMENT
# ==========================================

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():

    if not cart():

        flash(
            "Your cart is empty. Add items before checkout.",
            "info"
        )

        return redirect(url_for("home"))

    subtotal, discount, fee, total = cart_totals()

    if request.method == "POST":

        customer = request.form.get(
            "customer", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        address = request.form.get(
            "address", ""
        ).strip()

        payment = request.form.get(
            "payment",
            "Cash on delivery (demo)"
        )

        allowed_payments = [
            "Cash on delivery (demo)",
            "UPI (demo)",
            "Card (demo)"
        ]

        if not customer or not phone or not address:

            flash(
                "Please fill in all delivery details.",
                "error"
            )

            return redirect(url_for("checkout"))

        if not phone.isdigit() or len(phone) != 10:

            flash(
                "Please enter a valid 10-digit phone number.",
                "error"
            )

            return redirect(url_for("checkout"))

        if payment not in allowed_payments:

            flash(
                "Please select a valid payment method.",
                "error"
            )

            return redirect(url_for("checkout"))

        basket = cart()

        with connect() as c:

            cur = c.execute("""

                INSERT INTO orders (

                    customer,
                    phone,
                    address,
                    restaurant_id,
                    items,
                    subtotal,
                    discount,
                    fee,
                    total,
                    promo,
                    status,
                    payment,
                    created,
                    user_id

                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            """, (

                customer,

                phone,

                address,

                basket[0]["rid"],

                json.dumps(basket),

                subtotal,

                discount,

                fee,

                total,

                session.get("promo", ""),

                "Pending",

                payment,

                datetime.now().strftime(
                    "%d %b %Y, %I:%M %p"
                ),

                session["user_id"]

            ))

            order_id = cur.lastrowid

        # Clear cart after successful order placement.

        session["cart"] = []

        session.pop("promo", None)

        flash(
            "Your order has been placed successfully!",
            "success"
        )

        return redirect(
            url_for("order", oid=order_id)
        )

    return render_template(

        "checkout.html",

        subtotal=subtotal,

        discount=discount,

        fee=fee,

        total=total

    )


# ==========================================
# MY ORDERS
# ==========================================

@app.route("/orders")
@login_required
def orders():

    with connect() as c:

        rows = c.execute("""

            SELECT
                o.*,
                r.name AS restaurant

            FROM orders o

            JOIN restaurants r
            ON o.restaurant_id = r.id

            WHERE o.user_id = ?

            ORDER BY o.id DESC

        """, (session["user_id"],)).fetchall()

    return render_template(
        "orders.html",
        orders=rows
    )


# ==========================================
# ORDER TRACKING
# ==========================================

@app.route("/order/<int:oid>")
@login_required
def order(oid):

    with connect() as c:

        o = c.execute("""

            SELECT
                o.*,
                r.name AS restaurant

            FROM orders o

            JOIN restaurants r
            ON o.restaurant_id = r.id

            WHERE o.id = ?
            AND o.user_id = ?

        """, (
            oid,
            session["user_id"]
        )).fetchone()

    if not o:

        flash(
            "Order not found.",
            "error"
        )

        return redirect(url_for("orders"))

    items = json.loads(o["items"])

    return render_template(

        "order.html",

        o=o,

        items=items

    )


# ==========================================
# UPDATE ORDER TRACKING STATUS
# ==========================================

@app.post("/order/<int:oid>/next")
@login_required
def next_status(oid):

    with connect() as c:

        o = c.execute("""

            SELECT status

            FROM orders

            WHERE id = ?
            AND user_id = ?

        """, (
            oid,
            session["user_id"]
        )).fetchone()

        if o and o["status"] in TRANSITIONS:

            new_status = TRANSITIONS[o["status"]]

            c.execute("""

                UPDATE orders

                SET status = ?

                WHERE id = ?
                AND user_id = ?

            """, (
                new_status,
                oid,
                session["user_id"]
            ))

            flash(
                "Order status updated to " + new_status + ".",
                "success"
            )

        else:

            flash(
                "This order is already complete.",
                "info"
            )

    return redirect(
        url_for("order", oid=oid)
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000
    )
