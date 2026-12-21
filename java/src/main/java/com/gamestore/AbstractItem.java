package com.gamestore;

public abstract class AbstractItem {
    protected final int id;
    protected final String name;
    protected final double price;
    protected final boolean active;

    protected AbstractItem(int id, String name, double price, boolean active) {
        this.id = id;
        this.name = name;
        this.price = price;
        this.active = active;
    }

    public int getId() { return id; }
    public String getName() { return name; }
    public double getPrice() { return price; }
    public boolean isActive() { return active; }
}