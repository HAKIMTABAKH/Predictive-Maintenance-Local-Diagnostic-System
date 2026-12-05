package org.projet10.model;

/** Command envelope; threshold fields apply to set_thresholds. */
public record Command(String cmd, Double temp_warn, Double temp_crit, Double disp_crit) { }
