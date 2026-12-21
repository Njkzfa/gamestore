package com.gamestore;

public interface Purchasable {
    boolean canPurchase(User user);
    Transaction purchase(User user, PaymentProcessor processor);
}