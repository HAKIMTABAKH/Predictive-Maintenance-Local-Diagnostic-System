package org.projet10.model;

/** A device alert event. */
public record Alert(long ts, String type, double value, String level) { }
