package com.gamestore;

public class User {
    private final int id;
    private final String login;
    private double balance;

    public User(int id, String login, double balance) {
        this.id = id;
        this.login = login;
        this.balance = balance;
    }

    public int getId() { return id; }
    public String getLogin() { return login; }
    public double getBalance() { return balance; }

    public void debit(double amount) {
        if (amount < 0) throw new IllegalArgumentException("amount < 0");
        if (balance < amount) throw new InsufficientFundsException();
        balance = Math.round((balance - amount) * 100.0) / 100.0;
    }

    public void credit(double amount) {
        if (amount < 0) throw new IllegalArgumentException("amount < 0");
        balance = Math.round((balance + amount) * 100.0) / 100.0;
    }
}