"""Flask-приложение GameStore.

Запуск:
    python python/app.py
Открыть http://127.0.0.1:5000
"""

from __future__ import annotations

import sys
from pathlib import Path

from flask import Flask, jsonify, render_template, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from python import storage

app = Flask(__name__, template_folder="../templates", static_folder="../static")


@app.route("/")
def index():
    return render_template("index.html")


# ---------- Пользователи ----------

@app.route("/api/users", methods=["GET"])
def list_users():
    conn = storage.get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM users ORDER BY id")]
    conn.close()
    return jsonify(rows)


@app.route("/api/users", methods=["POST"])
def create_user():
    data = request.get_json(force=True)
    login = (data.get("login") or "").strip()
    balance = float(data.get("balance", 0))
    if not login:
        return jsonify({"error": "login required"}), 400
    if balance < 0:
        return jsonify({"error": "balance must be >= 0"}), 400

    conn = storage.get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO users(login, balance, currency_id, created_at) VALUES (?, ?, 1, ?)",
            (login, balance, storage.now_iso()),
        )
        conn.commit()
        user_id = cur.lastrowid
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400
    conn.close()
    return jsonify({"id": user_id, "login": login, "balance": balance}), 201


# ---------- Товары ----------

@app.route("/api/items", methods=["GET"])
def list_items():
    conn = storage.get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM items ORDER BY id")]
    conn.close()
    return jsonify(rows)


@app.route("/api/items", methods=["POST"])
def create_item():
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    item_type = (data.get("type") or "skin").strip()
    price = float(data.get("price_rub", 0))
    if not name:
        return jsonify({"error": "name required"}), 400
    if price < 0:
        return jsonify({"error": "price must be >= 0"}), 400

    conn = storage.get_connection()
    cur = conn.execute(
        "INSERT INTO items(name, type, price_rub, is_active) VALUES (?, ?, ?, 1)",
        (name, item_type, price),
    )
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return jsonify({"id": item_id, "name": name, "price_rub": price}), 201


@app.route("/api/items/<int:item_id>/toggle", methods=["PATCH"])
def toggle_item(item_id: int):
    conn = storage.get_connection()
    row = conn.execute("SELECT is_active FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "item not found"}), 404
    new_state = 0 if row["is_active"] else 1
    conn.execute("UPDATE items SET is_active = ? WHERE id = ?", (new_state, item_id))
    conn.commit()
    conn.close()
    return jsonify({"id": item_id, "is_active": bool(new_state)})


# ---------- Демо-данные ----------

@app.route("/api/seed", methods=["POST"])
def seed():
    conn = storage.get_connection()
    created_users = 0
    created_items = 0

    users = [
        ("PlayerOne", 1500.0),
        ("DragonSlayer", 2500.0),
        ("NoobMaster", 300.0),
    ]
    for login, balance in users:
        exists = conn.execute("SELECT 1 FROM users WHERE login = ?", (login,)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO users(login, balance, currency_id, created_at) VALUES (?, ?, 1, ?)",
                (login, balance, storage.now_iso()),
            )
            created_users += 1

    items = [
        ("Legendary Skin AK-47", "skin", 499.0),
        ("Battle Pass Season 3", "pass", 899.0),
        ("Gold Pack 500", "currency", 199.0),
        ("XP Boost 24h", "boost", 149.0),
        ("Secret Emote", "skin", 99.0),
    ]
    for name, item_type, price in items:
        exists = conn.execute("SELECT 1 FROM items WHERE name = ?", (name,)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO items(name, type, price_rub, is_active) VALUES (?, ?, ?, 1)",
                (name, item_type, price),
            )
            created_items += 1

    conn.commit()
    conn.close()
    return jsonify({"created_users": created_users, "created_items": created_items})


# ---------- Покупка одного товара (совместимость с тестами) ----------

@app.route("/api/purchase", methods=["POST"])
def purchase():
    data = request.get_json(force=True)
    user_id = int(data.get("user_id", 0))
    item_id = int(data.get("item_id", 0))
    key = (data.get("idempotency_key") or "").strip()
    if not key:
        return jsonify({"error": "idempotency_key required"}), 400
    return checkout_core(user_id, key, [{"item_id": item_id, "quantity": 1}])


# ---------- Покупка корзины ----------

@app.route("/api/checkout", methods=["POST"])
def checkout():
    data = request.get_json(force=True)
    user_id = int(data.get("user_id", 0))
    key = (data.get("idempotency_key") or "").strip()
    items = data.get("items") or []
    if not key:
        return jsonify({"error": "idempotency_key required"}), 400
    if not items:
        return jsonify({"status": "error", "reason": "empty_cart"}), 400
    for it in items:
        if int(it.get("quantity", 0)) <= 0:
            return jsonify({"status": "error", "reason": "validation_error"}), 400
    return checkout_core(user_id, key, items)


def checkout_core(user_id: int, key: str, items: list[dict]):
    conn = storage.get_connection()

    # Идемпотентность
    tx = conn.execute(
        "SELECT * FROM transactions WHERE idempotency_key = ?", (key,)
    ).fetchone()
    if tx is not None:
        order = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (tx["order_id"],)
        ).fetchone()
        user = conn.execute(
            "SELECT * FROM users WHERE id = ?", (order["user_id"],)
        ).fetchone()
        conn.close()
        return jsonify({
            "status": tx["status"],
            "transaction_id": key,
            "new_balance": user["balance"] if user else None,
            "idempotent": True,
        }), 200

    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        conn.close()
        return jsonify({"status": "error", "reason": "user_not_found"}), 404

    # Загружаем товары
    total = 0.0
    resolved = []
    for it in items:
        item_id = int(it["item_id"])
        qty = int(it.get("quantity", 1))
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            conn.close()
            return jsonify({"status": "error", "reason": "item_not_found", "item_id": item_id}), 400
        if not row["is_active"]:
            conn.close()
            return jsonify({"status": "error", "reason": "item_unavailable", "item_id": item_id}), 400
        total += row["price_rub"] * qty
        resolved.append((row, qty))

    total = round(total, 2)
    if user["balance"] < total:
        conn.close()
        return jsonify({"status": "error", "reason": "insufficient_funds", "required": total, "balance": user["balance"]}), 400

    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "UPDATE users SET balance = balance - ? WHERE id = ?", (total, user_id)
        )
        order_cur = conn.execute(
            "INSERT INTO orders(user_id, total, status, created_at) VALUES (?, ?, 'paid', ?)",
            (user_id, total, storage.now_iso()),
        )
        order_id = order_cur.lastrowid

        for row, qty in resolved:
            conn.execute(
                "INSERT INTO order_items(order_id, item_id, quantity, price) VALUES (?, ?, ?, ?)",
                (order_id, row["id"], qty, row["price_rub"]),
            )
            inv = conn.execute(
                "SELECT id FROM inventory WHERE user_id = ? AND item_id = ?",
                (user_id, row["id"]),
            ).fetchone()
            if inv:
                conn.execute(
                    "UPDATE inventory SET quantity = quantity + ? WHERE id = ?",
                    (qty, inv["id"]),
                )
            else:
                conn.execute(
                    "INSERT INTO inventory(user_id, item_id, quantity, acquired_at) VALUES (?, ?, ?, ?)",
                    (user_id, row["id"], qty, storage.now_iso()),
                )

        conn.execute(
            "INSERT INTO transactions(order_id, idempotency_key, payment_method, status, created_at) "
            "VALUES (?, ?, 'internal', 'success', ?)",
            (order_id, key, storage.now_iso()),
        )
        conn.commit()
        new_balance = conn.execute(
            "SELECT balance FROM users WHERE id = ?", (user_id,)
        ).fetchone()["balance"]
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"status": "error", "reason": str(e)}), 500
    conn.close()

    return jsonify({
        "status": "success",
        "transaction_id": key,
        "order_id": order_id,
        "total": total,
        "new_balance": round(new_balance, 2),
    }), 201


@app.route("/api/cancel/<key>", methods=["POST"])
def cancel(key: str):
    conn = storage.get_connection()
    tx = conn.execute(
        "SELECT * FROM transactions WHERE idempotency_key = ?", (key,)
    ).fetchone()
    if tx is None:
        conn.close()
        return jsonify({"status": "error", "reason": "transaction_not_found"}), 404
    if tx["status"] == "cancelled":
        conn.close()
        return jsonify({"status": "error", "reason": "already_cancelled"}), 400

    order = conn.execute(
        "SELECT * FROM orders WHERE id = ?", (tx["order_id"],)
    ).fetchone()
    if order is None:
        conn.close()
        return jsonify({"error": "order not found"}), 500

    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "UPDATE transactions SET status = 'cancelled' WHERE id = ?", (tx["id"],)
        )
        conn.execute(
            "UPDATE orders SET status = 'cancelled' WHERE id = ?", (order["id"],)
        )
        conn.execute(
            "UPDATE users SET balance = balance + ? WHERE id = ?",
            (order["total"], order["user_id"]),
        )
        items = conn.execute(
            "SELECT item_id, quantity FROM order_items WHERE order_id = ?",
            (order["id"],),
        ).fetchall()
        for row in items:
            conn.execute(
                "UPDATE inventory SET quantity = MAX(0, quantity - ?) "
                "WHERE user_id = ? AND item_id = ?",
                (row["quantity"], order["user_id"], row["item_id"]),
            )
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 500
    conn.close()
    return jsonify({"status": "success", "transaction_id": key, "refunded": order["total"]})


# ---------- Инвентарь, транзакции, статистика ----------

@app.route("/api/inventory/<int:user_id>", methods=["GET"])
def inventory(user_id: int):
    conn = storage.get_connection()
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT i.id, i.item_id, it.name, i.quantity, i.acquired_at "
            "FROM inventory i JOIN items it ON it.id = i.item_id "
            "WHERE i.user_id = ?",
            (user_id,),
        )
    ]
    conn.close()
    return jsonify(rows)


@app.route("/api/transactions", methods=["GET"])
def transactions():
    conn = storage.get_connection()
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT t.id, t.idempotency_key, t.status, t.created_at, "
            "o.user_id, o.total, o.status AS order_status "
            "FROM transactions t JOIN orders o ON o.id = t.order_id "
            "ORDER BY t.id DESC"
        )
    ]
    conn.close()
    return jsonify(rows)


@app.route("/api/stats", methods=["GET"])
def stats():
    conn = storage.get_connection()
    total_purchases = conn.execute(
        "SELECT COUNT(*) AS n FROM transactions WHERE status = 'success'"
    ).fetchone()["n"]
    total_sum = conn.execute(
        "SELECT COALESCE(SUM(o.total), 0) AS s FROM transactions t "
        "JOIN orders o ON o.id = t.order_id WHERE t.status = 'success'"
    ).fetchone()["s"]
    cancelled = conn.execute(
        "SELECT COUNT(*) AS n FROM transactions WHERE status = 'cancelled'"
    ).fetchone()["n"]
    conn.close()
    return jsonify({
        "total_purchases": total_purchases,
        "total_sum": round(total_sum, 2),
        "cancelled": cancelled,
    })


if __name__ == "__main__":
    storage.init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)