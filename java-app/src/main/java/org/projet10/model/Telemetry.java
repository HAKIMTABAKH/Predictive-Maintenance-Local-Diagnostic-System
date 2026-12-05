package org.projet10.model;

/** One sensor sample published by the ESP32. */
public record Telemetry(long ts, double temp, double hum, double dist, String state) { }
