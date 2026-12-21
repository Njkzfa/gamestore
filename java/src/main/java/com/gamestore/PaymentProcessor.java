package com.gamestore;

public interface PaymentProcessor {
    Transaction charge(User user, double amount, String idempotencyKey);
}