package com.gamestore;

public class ItemUnavailableException extends RuntimeException {
    public ItemUnavailableException() {
        super("item_unavailable");
    }
}