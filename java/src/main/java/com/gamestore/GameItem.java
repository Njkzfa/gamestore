package com.gamestore;

public class GameItem extends AbstractItem implements Purchasable {
    public GameItem(int id, String name, double price, boolean active) {
        super(id, name, price, active);
    }

    @Override
    public boolean canPurchase(User user) {
        return isActive() && user.getBalance() >= price;
    }

    @Override
    public Transaction purchase(User user, PaymentProcessor processor) {
        if (!isActive()) throw new ItemUnavailableException();
        if (!canPurchase(user)) throw new InsufficientFundsException();
        user.debit(price);
        return processor.charge(user, price, null);
    }
}