package com.gamestore;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Точка входа Java-реализации.
 *
 * Читает JSON со stdin, выполняет операции покупки, печатает JSON в stdout.
 * Формат входа:
 * {
 *   "users": [{"id":1,"login":"u1","balance":1000}, ...],
 *   "items": [{"id":1,"name":"skin","price":300,"is_active":true}, ...],
 *   "operations": [{"user_id":1,"item_id":1,"idempotency_key":"k1"}, ...]
 * }
 * Формат выхода:
 * {
 *   "results": [{"idempotency_key":"k1","status":"success","new_balance":700}, ...],
 *   "inventory": [{"user_id":1,"item_id":1,"quantity":1}, ...]
 * }
 */
public class Main {
    public static void main(String[] args) throws Exception {
        Reader reader = new InputStreamReader(System.in, StandardCharsets.UTF_8);
        JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();

        GameStore store = new GameStore();

        JsonArray users = root.getAsJsonArray("users");
        for (JsonElement el : users) {
            JsonObject u = el.getAsJsonObject();
            store.addUser(new User(
                    u.get("id").getAsInt(),
                    u.get("login").getAsString(),
                    u.get("balance").getAsDouble()
            ));
        }

        JsonArray items = root.getAsJsonArray("items");
        for (JsonElement el : items) {
            JsonObject it = el.getAsJsonObject();
            store.addItem(new GameItem(
                    it.get("id").getAsInt(),
                    it.get("name").getAsString(),
                    it.get("price").getAsDouble(),
                    it.has("is_active") && it.get("is_active").getAsBoolean()
            ));
        }

        JsonArray ops = root.getAsJsonArray("operations");
        List<Map<String, Object>> results = new ArrayList<>();
        for (JsonElement el : ops) {
            JsonObject op = el.getAsJsonObject();
            int userId = op.get("user_id").getAsInt();
            int itemId = op.get("item_id").getAsInt();
            String key = op.get("idempotency_key").getAsString();

            Map<String, Object> row = new LinkedHashMap<>();
            row.put("idempotency_key", key);
            try {
                Transaction tx = store.purchase(userId, itemId, key);
                row.put("status", tx.getStatus());
                row.put("new_balance", tx.getNewBalance());
            } catch (InsufficientFundsException e) {
                row.put("status", "error");
                row.put("reason", "insufficient_funds");
            } catch (ItemUnavailableException e) {
                row.put("status", "error");
                row.put("reason", "item_unavailable");
            } catch (IllegalArgumentException e) {
                row.put("status", "error");
                row.put("reason", e.getMessage());
            }
            results.add(row);
        }

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("results", results);
        out.put("inventory", store.getInventory());

        Gson gson = new GsonBuilder().setPrettyPrinting().create();
        System.out.println(gson.toJson(out));
    }
}