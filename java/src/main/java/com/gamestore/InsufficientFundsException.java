package com.gamestore;

public class InsufficientFundsException extends RuntimeException {
    public InsufficientFundsException() {
        super("insufficient_funds");
    }
}