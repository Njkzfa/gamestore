"""Процедурная реализация логики игрового магазина.

Работает со словарями и не зависит от БД и веб-фреймворка.
Используется как эталон для сравнения с Java-реализацией.
"""

from __future__ import annotations

from typing import Any


def check_balance(balance: float, price: float) -> bool:
    """Проверка достаточности средств."""
    return balance >= price


def calculate_cart(items: list[dict[str, Any]]) -> float:
    """Расчёт стоимости корзины."""
    total = 0.0
    for item in items:
        total += item["price"] * item["quantity"]
    return round(total, 2)


def process_purchase(
    user_id: int,
    item_id: int,
    idempotency_key: str,
    db: dict[str, Any],
) -> dict[str, Any]:
    """Идемпотентная покупка одного товара.

    db — словарь с ключами users, items, inventory, transactions.
    """
    if idempotency_key in db["transactions"]:
        return dict(db["transactions"][idempotency_key])

    user = db["users"].get(user_id)
    item = db["items"].get(item_id)

    if user is None:
        return {"status": "error", "reason": "user_not_found"}
    if item is None:
        return {"status": "error", "reason": "item_not_found"}
    if not item.get("is_active", True):
        return {"status": "error", "reason": "item_unavailable"}
    if not check_balance(user["balance"], item["price"]):
        return {"status": "error", "reason": "insufficient_funds"}

    user["balance"] = round(user["balance"] - item["price"], 2)

    inv = db["inventory"]
    for row in inv:
        if row["user_id"] == user_id and row["item_id"] == item_id:
            row["quantity"] += 1
            break
    else:
        inv.append({"user_id": user_id, "item_id": item_id, "quantity": 1})

    result = {
        "status": "success",
        "transaction_id": idempotency_key,
        "new_balance": user["balance"],
    }
    db["transactions"][idempotency_key] = result
    return result


def cancel_purchase(idempotency_key: str, db: dict[str, Any]) -> dict[str, Any]:
    """Отмена покупки по ключу идемпотентности."""
    tx = db["transactions"].get(idempotency_key)
    if tx is None:
        return {"status": "error", "reason": "transaction_not_found"}
    if tx.get("status") == "cancelled":
        return {"status": "error", "reason": "already_cancelled"}
    return {"status": "success", "transaction_id": idempotency_key}