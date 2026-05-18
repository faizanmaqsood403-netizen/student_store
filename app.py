from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
import stripe

stripe.api_key = "sk_test_51TYVtvIrGZZehV5LXEMUAU81lDUclQZSWZYrSPwnTVlcGYU2ZAzV3ahKz5gqbwqQcuIPUzC7Zp5sPDXL1GSj79YP00ZfMVnwJ8"
app = Flask(__name__)
app.secret_key = "final_project_key"

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def db():
    conn = sqlite3.connect("store.db")
    conn.row_factory = sqlite3.Row
    return conn

# TABLES
conn = db()

conn.execute("""
CREATE TABLE IF NOT EXISTS users(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT,
password TEXT
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS products(
id INTEGER PRIMARY KEY AUTOINCREMENT,
title TEXT,
description TEXT,
price INTEGER,
category TEXT
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS orders(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT,
total INTEGER,
method TEXT
)
""")

conn.commit()
conn.close()

# HOME
@app.route("/")
def home():
    conn = db()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    return render_template("index.html", products=products)

# SIGNUP
@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        conn = db()
        conn.execute("INSERT INTO users(username,password) VALUES (?,?)",
                     (request.form["username"], request.form["password"]))
        conn.commit()
        conn.close()
        return redirect("/login")
    return render_template("signup.html")

# LOGIN
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":

        u = request.form["username"]
        p = request.form["password"]

        if u == "admin" and p == "1234":
            session["admin"] = True
            return redirect("/admin")

        conn = db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p)).fetchone()
        conn.close()

        if user:
            session["user"] = u
            return redirect("/")

    return render_template("login.html")

# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ADD CART
@app.route("/add/<int:id>")
def add(id):
    cart = session.get("cart", [])
    cart.append(id)
    session["cart"] = cart
    return redirect("/cart")

# CART
@app.route("/cart")
def cart():
    conn = db()
    cart = session.get("cart", [])

    products = []
    total = 0

    for i in cart:
        p = conn.execute("SELECT * FROM products WHERE id=?", (i,)).fetchone()
        if p:
            products.append(p)
            total += p["price"]

    conn.close()
    return render_template("cart.html", products=products, total=total)

# REMOVE
@app.route("/remove/<int:id>")
def remove(id):
    cart = session.get("cart", [])
    if id in cart:
        cart.remove(id)
    session["cart"] = cart
    return redirect("/cart")

# CHECKOUT
@app.route("/checkout")
def checkout():
    conn = db()
    cart = session.get("cart", [])

    products = []
    total = 0

    for i in cart:
        p = conn.execute("SELECT * FROM products WHERE id=?", (i,)).fetchone()
        if p:
            products.append(p)
            total += p["price"]

    conn.close()
    return render_template("checkout.html", products=products, total=total)

# PAYMENT PAGE
@app.route("/payment")
def payment():
    conn = db()
    cart = session.get("cart", [])

    total = 0
    for i in cart:
        p = conn.execute("SELECT * FROM products WHERE id=?", (i,)).fetchone()
        if p:
            total += p["price"]

    conn.close()
    return render_template("payment.html", total=total)

# CONFIRM PAYMENT
@app.route("/confirm_payment", methods=["POST"])
def confirm_payment():

    method = request.form["method"]

    if not session.get("user"):
        return redirect("/login")

    conn = db()
    cart = session.get("cart", [])

    total = 0

    for i in cart:
        p = conn.execute("SELECT * FROM products WHERE id=?", (i,)).fetchone()
        if p:
            total += p["price"]

    conn.execute("INSERT INTO orders(username,total,method) VALUES (?,?,?)",
                 (session["user"], total, method))

    conn.commit()
    conn.close()

    session["cart"] = []

    return render_template("success.html", total=total, method=method)

# ADMIN
@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()

    return render_template("admin.html", products=products)

# ADD PRODUCT
@app.route("/add_product", methods=["POST"])
def add_product():

    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    conn.execute("INSERT INTO products(title,description,price,category) VALUES (?,?,?,?)",
                 (request.form["title"],
                  request.form["desc"],
                  request.form["price"],
                  request.form["category"]))
    conn.commit()
    conn.close()

    return redirect("/admin")

if __name__ == "__main__":
    app.run(debug=True)