package com.gamestore;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class GameStore {
    private final Map<Integer, User> users = new HashMap<>();
    private final Map<Integer, GameItem> items = new HashMap<>();
    private final List<Map<String, Object>> inventory = new ArrayList<>();
    private final Map<String, Transaction> transactions = new HashMap<>();

    public void addUser(User user) { users.put(user.getId(), user); }
    public void addItem(GameItem item) { items.put(item.getId(), item); }

    public Transaction purchase(int userId, int itemId, String key) {
        if (transactions.containsKey(key)) {
            return transactions.get(key);
        }
        User user = users.get(userId);
        GameItem item = items.get(itemId);
        if (user == null) throw new IllegalArgumentException("user_not_found");
        if (item == null) throw new IllegalArgumentException("item_not_found");
        if (!item.isActive()) throw new ItemUnavailableException();
        if (!item.canPurchase(user)) throw new InsufficientFundsException();

        user.debit(item.getPrice());
        addToInventory(userId, itemId);
        Transaction tx = new Transaction(key, "success", user.getBalance());
        transactions.put(key, tx);
        return tx;
    }

    private void addToInventory(int userId, int itemId) {
        for (Map<String, Object> row : inventory) {
            if ((int) row.get("user_id") == userId && (int) row.get("item_id") == itemId) {
                row.put("quantity", (int) row.get("quantity") + 1);
                return;
            }
        }
        Map<String, Object> row = new HashMap<>();
        row.put("user_id", userId);
        row.put("item_id", itemId);
        row.put("quantity", 1);
        inventory.add(row);
    }

    public double getBalance(int userId) { return users.get(userId).getBalance(); }
    public List<Map<String, Object>> getInventory() { return inventory; }
    public Map<String, Transaction> getTransactions() { return transactions; }
}