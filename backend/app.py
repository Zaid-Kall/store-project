import os
from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2

app = Flask(__name__)
CORS(app)

def get_connection():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=5432,
        dbname="store",
        user="admin",
        password="admin123"
    )

@app.route("/")
def home():
    return "Store backend is running"


@app.route("/products", methods=["GET"])
def get_products():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, price, stock FROM products")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    products = []
    for row in rows:
        products.append({
            "id": row[0],
            "name": row[1],
            "price": float(row[2]),
            "stock": row[3]
        })
    return jsonify(products)


@app.route("/products", methods=["POST"])
def add_product():
    data = request.get_json()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO products (name, price, stock) VALUES (%s, %s, %s) RETURNING id",
        (data["name"], data["price"], data["stock"])
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"id": new_id, "message": "Product added"}), 201


@app.route("/customers", methods=["GET"])
def get_customers():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, email FROM customers")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    customers = []
    for row in rows:
        customers.append({
            "id": row[0],
            "name": row[1],
            "email": row[2]
        })
    return jsonify(customers)


@app.route("/customers", methods=["POST"])
def add_customer():
    data = request.get_json()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO customers (name, email) VALUES (%s, %s) RETURNING id",
        (data["name"], data["email"])
    )
    new_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"id": new_id, "message": "Customer added"}), 201


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json()
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO orders (customer_id) VALUES (%s) RETURNING id",
        (data["customer_id"],)
    )
    order_id = cur.fetchone()[0]

    for item in data["items"]:
        cur.execute(
            "INSERT INTO order_items (order_id, product_id, quantity) VALUES (%s, %s, %s)",
            (order_id, item["product_id"], item["quantity"])
        )

    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"order_id": order_id, "message": "Order created"}), 201


@app.route("/orders", methods=["GET"])
def get_orders():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT o.id, c.name, p.name, oi.quantity, p.price
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        JOIN order_items oi ON oi.order_id = o.id
        JOIN products p ON oi.product_id = p.id
        ORDER BY o.id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    orders = []
    for row in rows:
        orders.append({
            "order_id": row[0],
            "customer": row[1],
            "product": row[2],
            "quantity": row[3],
            "price": float(row[4])
        })
    return jsonify(orders)

@app.route("/ml/metrics", methods=["GET"])
def get_ml_metrics():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT model, accuracy, precision_, recall, f1,
               train_seconds, is_best, n_train, n_test
        FROM model_metrics
        ORDER BY f1 DESC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    metrics = []
    for row in rows:
        metrics.append({
            "model": row[0],
            "accuracy": float(row[1]),
            "precision": float(row[2]),
            "recall": float(row[3]),
            "f1": float(row[4]),
            "train_seconds": float(row[5]),
            "is_best": row[6],
            "n_train": row[7],
            "n_test": row[8]
        })
    return jsonify(metrics)


@app.route("/ml/predictions", methods=["GET"])
def get_ml_predictions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT customer_id, churn_probability, predicted_churn, actual_churn
        FROM churn_predictions
        ORDER BY churn_probability DESC
        LIMIT 10
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    predictions = []
    for row in rows:
        predictions.append({
            "customer_id": row[0],
            "probability": float(row[1]),
            "predicted": int(row[2]),
            "actual": int(row[3])
        })
    return jsonify(predictions)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)