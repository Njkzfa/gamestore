"""Запуск всех тестов без pytest."""

import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tests import test_store

TESTS = [
    test_store.test_check_balance,
    test_store.test_calculate_cart,
    test_store.test_purchase_success,
    test_store.test_purchase_idempotency,
    test_store.test_purchase_insufficient_funds,
    test_store.test_purchase_item_unavailable,
    test_store.test_purchase_not_found,
    test_store.test_python_java_agreement,
]


def main() -> int:
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"OK   {test.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {test.__name__}")
            traceback.print_exc()
    print(f"\nВсего: {len(TESTS)}, провалено: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())