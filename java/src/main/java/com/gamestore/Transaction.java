package com.gamestore;

public class Transaction {
    private final String idempotencyKey;
    private final String status;
    private final double newBalance;

    public Transaction(String idempotencyKey, String status, double newBalance) {
        this.idempotencyKey = idempotencyKey;
        this.status = status;
        this.newBalance = newBalance;
    }

    public String getIdempotencyKey() { return idempotencyKey; }
    public String getStatus() { return status; }
    public double getNewBalance() { return newBalance; }
}