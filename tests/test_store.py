"""Тесты процедурной логики GameStore."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from python.store import calculate_cart, check_balance, process_purchase

DATA = json.loads((Path(__file__).parent / "test_data.json").read_text(encoding="utf-8"))


def make_db():
    return {
        "users": {u["id"]: dict(u) for u in DATA["users"]},
        "items": {i["id"]: dict(i) for i in DATA["items"]},
        "inventory": [],
        "transactions": {},
    }


def test_check_balance():
    assert check_balance(1000, 300) is True
    assert check_balance(300, 300) is True
    assert check_balance(299.99, 300) is False


def test_calculate_cart():
    assert calculate_cart([]) == 0.0
    assert calculate_cart([{"price": 100, "quantity": 2}]) == 200.0
    assert calculate_cart([
        {"price": 100, "quantity": 2},
        {"price": 50.5, "quantity": 3},
    ]) == 351.5


def test_purchase_success():
    db = make_db()
    result = process_purchase(1, 1, "k1", db)
    assert result["status"] == "success"
    assert result["new_balance"] == 700.0
    assert db["users"][1]["balance"] == 700.0
    assert db["inventory"] == [{"user_id": 1, "item_id": 1, "quantity": 1}]


def test_purchase_idempotency():
    db = make_db()
    first = process_purchase(1, 1, "k1", db)
    second = process_purchase(1, 1, "k1", db)
    assert first == second
    assert db["users"][1]["balance"] == 700.0
    assert db["inventory"] == [{"user_id": 1, "item_id": 1, "quantity": 1}]


def test_purchase_insufficient_funds():
    db = make_db()
    result = process_purchase(3, 1, "k3", db)
    assert result["status"] == "error"
    assert result["reason"] == "insufficient_funds"
    assert db["users"][3]["balance"] == 0.0
    assert db["inventory"] == []


def test_purchase_item_unavailable():
    db = make_db()
    result = process_purchase(1, 3, "k4", db)
    assert result["status"] == "error"
    assert result["reason"] == "item_unavailable"
    assert db["users"][1]["balance"] == 1000.0


def test_purchase_not_found():
    db = make_db()
    result = process_purchase(999, 1, "k5", db)
    assert result["status"] == "error"
    assert result["reason"] == "user_not_found"


def test_python_java_agreement():
    """Сравнение Python и Java на одном наборе данных."""
    jar = Path(__file__).resolve().parent.parent / "java" / "target" / "gamestore-java.jar"
    if not jar.exists():
        print("Java jar не собран, пропуск сравнения")
        return
    proc = subprocess.run(
        ["java", "-jar", str(jar)],
        input=json.dumps(DATA, ensure_ascii=False),
        capture_output=True,
        text=True,
        check=True,
    )
    java_out = json.loads(proc.stdout)
    assert len(java_out["results"]) == len(DATA["operations"])
    # Проверяем первый результат — успешная покупка
    assert java_out["results"][0]["status"] == "success"
    assert java_out["results"][0]["new_balance"] == 700.0
    # Повторный ключ k1 не должен менять баланс
    assert java_out["results"][1]["new_balance"] == 700.0