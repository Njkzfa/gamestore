"""Работа с SQLite для GameStore."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "gamestore.db"
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def now_iso() -> str:
    """Текущее время в ISO-формате UTC."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_connection() -> sqlite3.Connection:
    """Открывает соединение с SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Создаёт схему БД и начальные данные."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()

    cur = conn.execute("SELECT COUNT(*) AS n FROM currencies")
    if cur.fetchone()["n"] == 0:
        conn.execute(
            "INSERT INTO currencies(name, exchange_rate) VALUES (?, ?)",
            ("RUB", 1.0),
        )
        conn.execute(
            "INSERT INTO currencies(name, exchange_rate) VALUES (?, ?)",
            ("GOLD", 0.01),
        )
        conn.commit()
    conn.close()


def snapshot() -> dict[str, Any]:
    """Возвращает снимок БД в формате store.py."""
    conn = get_connection()
    users = {
        r["id"]: {
            "id": r["id"],
            "login": r["login"],
            "balance": r["balance"],
            "currency_id": r["currency_id"],
        }
        for r in conn.execute("SELECT * FROM users")
    }
    items = {
        r["id"]: {
            "id": r["id"],
            "name": r["name"],
            "type": r["type"],
            "price": r["price_rub"],
            "price_rub": r["price_rub"],
            "price_game_currency": r["price_game_currency"],
            "is_active": bool(r["is_active"]),
        }
        for r in conn.execute("SELECT * FROM items")
    }
    inventory = [
        {
            "user_id": r["user_id"],
            "item_id": r["item_id"],
            "quantity": r["quantity"],
        }
        for r in conn.execute("SELECT * FROM inventory")
    ]
    transactions = {
        r["idempotency_key"]: {
            "status": r["status"],
            "transaction_id": r["idempotency_key"],
        }
        for r in conn.execute("SELECT * FROM transactions")
    }
    conn.close()
    return {
        "users": users,
        "items": items,
        "inventory": inventory,
        "transactions": transactions,
    }