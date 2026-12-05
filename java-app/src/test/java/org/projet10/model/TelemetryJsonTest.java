package org.projet10.model;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class TelemetryJsonTest {
    @Test
    void serializesAndParsesSampleTelemetry() {
        Telemetry sample = new Telemetry(0, 24.5, 40.1, 35.2, "NORMAL");
        String json = ContractJson.toJson(sample);
        Telemetry parsed = ContractJson.fromJson(json, Telemetry.class);

        assertEquals(sample, parsed);
    }
}
