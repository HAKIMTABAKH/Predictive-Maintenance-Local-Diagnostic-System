package org.projet10.model;

import com.google.gson.Gson;

/** Shared JSON conversion for MQTT contract model objects. */
public final class ContractJson {
    private static final Gson GSON = new Gson();

    private ContractJson() { }

    public static String toJson(Object value) {
        return GSON.toJson(value);
    }

    public static <T> T fromJson(String json, Class<T> type) {
        return GSON.fromJson(json, type);
    }
}
