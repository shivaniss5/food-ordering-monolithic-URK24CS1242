from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "food_ordering_secret_key"

DATABASE = "database/food_ordering.db"


# Database connection
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# Create database and tables
def init_db():
    os.makedirs("database", exist_ok=True)

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        location TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS menu (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER,
        item_name TEXT,
        description TEXT,
        price REAL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        total REAL,
        status TEXT DEFAULT 'Placed'
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        item_id INTEGER,
        quantity INTEGER
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        amount REAL,
        status TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER,
        delivery_person TEXT,
        status TEXT
    )
    """)

    # Sample restaurants and menu items
    cursor.execute("SELECT COUNT(*) FROM restaurants")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO restaurants (name, location) VALUES (?, ?)",
            ("Food Palace", "Coimbatore")
        )
        cursor.execute(
            "INSERT INTO restaurants (name, location) VALUES (?, ?)",
            ("Tasty Corner", "Coimbatore")
        )

        cursor.execute("""
            INSERT INTO menu (restaurant_id, item_name, description, price)
            VALUES (1, 'Veg Burger', 'Fresh vegetable burger', 100)
        """)
        cursor.execute("""
            INSERT INTO menu (restaurant_id, item_name, description, price)
            VALUES (1, 'Pizza', 'Cheese pizza', 200)
        """)
        cursor.execute("""
            INSERT INTO menu (restaurant_id, item_name, description, price)
            VALUES (2, 'Fried Rice', 'Vegetable fried rice', 120)
        """)
        cursor.execute("""
            INSERT INTO menu (restaurant_id, item_name, description, price)
            VALUES (2, 'Sandwich', 'Grilled sandwich', 80)
        """)

    conn.commit()
    conn.close()


# Home page
@app.route("/")
def home():
    conn = get_db()
    restaurants = conn.execute("SELECT * FROM restaurants").fetchall()
    conn.close()
    return render_template("index.html", restaurants=restaurants)


# Feature 1: User Management - Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            flash("Registration successful. Please login.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered.")
        finally:
            conn.close()

    return render_template("register.html")


# Feature 1: User Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# Feature 2: Restaurant Management
@app.route("/restaurants")
def restaurants():
    conn = get_db()
    data = conn.execute("SELECT * FROM restaurants").fetchall()
    conn.close()
    return render_template("restaurants.html", restaurants=data)


# Feature 3: Menu Management
@app.route("/menu/<int:restaurant_id>")
def menu(restaurant_id):
    conn = get_db()

    restaurant = conn.execute(
        "SELECT * FROM restaurants WHERE id=?",
        (restaurant_id,)
    ).fetchone()

    items = conn.execute(
        "SELECT * FROM menu WHERE restaurant_id=?",
        (restaurant_id,)
    ).fetchall()

    conn.close()
    return render_template("menu.html", restaurant=restaurant, items=items)


# Feature 4: Shopping Cart
@app.route("/add_to_cart/<int:item_id>")
def add_to_cart(item_id):
    if "user_id" not in session:
        flash("Please login before adding items.")
        return redirect(url_for("login"))

    cart = session.get("cart", {})
    cart[str(item_id)] = cart.get(str(item_id), 0) + 1
    session["cart"] = cart

    flash("Item added to cart.")
    return redirect(request.referrer or url_for("home"))


@app.route("/cart")
def cart():
    cart_items = []
    total = 0

    conn = get_db()

    for item_id, quantity in session.get("cart", {}).items():
        item = conn.execute(
            "SELECT * FROM menu WHERE id=?",
            (item_id,)
        ).fetchone()

        if item:
            subtotal = item["price"] * quantity
            total += subtotal
            cart_items.append({
                "item": item,
                "quantity": quantity,
                "subtotal": subtotal
            })

    conn.close()
    return render_template("cart.html", cart_items=cart_items, total=total)


@app.route("/update_cart/<int:item_id>/<action>")
def update_cart(item_id, action):
    cart = session.get("cart", {})
    key = str(item_id)

    if key in cart:
        if action == "increase":
            cart[key] += 1
        elif action == "decrease":
            cart[key] -= 1
            if cart[key] <= 0:
                del cart[key]
        elif action == "remove":
            del cart[key]

    session["cart"] = cart
    return redirect(url_for("cart"))


# Feature 5: Order Management
@app.route("/place_order", methods=["POST"])
def place_order():
    if "user_id" not in session:
        return redirect(url_for("login"))

    cart = session.get("cart", {})
    if not cart:
        flash("Your cart is empty.")
        return redirect(url_for("cart"))

    conn = get_db()
    total = 0
    order_items = []

    for item_id, quantity in cart.items():
        item = conn.execute(
            "SELECT * FROM menu WHERE id=?",
            (item_id,)
        ).fetchone()

        if item:
            total += item["price"] * quantity
            order_items.append((item_id, quantity))

    if not order_items:
        conn.close()
        flash("No valid items in cart.")
        return redirect(url_for("cart"))

    cursor = conn.execute(
        "INSERT INTO orders (user_id, total) VALUES (?, ?)",
        (session["user_id"], total)
    )
    order_id = cursor.lastrowid

    for item_id, quantity in order_items:
        conn.execute(
            "INSERT INTO order_items (order_id, item_id, quantity) VALUES (?, ?, ?)",
            (order_id, item_id, quantity)
        )

    conn.commit()
    conn.close()

    session["cart"] = {}
    return redirect(url_for("payment", order_id=order_id))


# Feature 6: Payment Management (Simulated)
@app.route("/payment/<int:order_id>", methods=["GET", "POST"])
def payment(order_id):
    conn = get_db()

    order = conn.execute(
        "SELECT * FROM orders WHERE id=? AND user_id=?",
        (order_id, session.get("user_id"))
    ).fetchone()

    if not order:
        conn.close()
        return redirect(url_for("home"))

    if request.method == "POST":
        conn.execute(
            "INSERT INTO payments (order_id, amount, status) VALUES (?, ?, ?)",
            (order_id, order["total"], "Successful")
        )
        conn.execute(
            "UPDATE orders SET status='Paid' WHERE id=?",
            (order_id,)
        )
        conn.commit()
        conn.close()
        flash("Simulated payment successful!")
        return redirect(url_for("track_order", order_id=order_id))

    conn.close()
    return render_template("payment.html", order=order)


# Feature 7: Order Tracking
@app.route("/track/<int:order_id>")
def track_order(order_id):
    conn = get_db()

    order = conn.execute(
        "SELECT * FROM orders WHERE id=? AND user_id=?",
        (order_id, session.get("user_id"))
    ).fetchone()

    conn.close()

    if not order:
        return redirect(url_for("home"))

    return render_template("track.html", order=order)


# Feature 8: Delivery Management
@app.route("/delivery/<int:order_id>", methods=["GET", "POST"])
def delivery(order_id):
    conn = get_db()

    if request.method == "POST":
        delivery_person = request.form["delivery_person"]
        status = request.form["status"]

        existing = conn.execute(
            "SELECT * FROM deliveries WHERE order_id=?",
            (order_id,)
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE deliveries SET delivery_person=?, status=? WHERE order_id=?",
                (delivery_person, status, order_id)
            )
        else:
            conn.execute(
                "INSERT INTO deliveries (order_id, delivery_person, status) VALUES (?, ?, ?)",
                (order_id, delivery_person, status)
            )

        conn.commit()

    order = conn.execute(
        "SELECT * FROM orders WHERE id=?",
        (order_id,)
    ).fetchone()

    delivery_info = conn.execute(
        "SELECT * FROM deliveries WHERE order_id=?",
        (order_id,)
    ).fetchone()

    conn.close()
    return render_template(
        "delivery.html",
        order=order,
        delivery=delivery_info
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)