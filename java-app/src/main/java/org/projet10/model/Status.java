package org.projet10.model;

/** Connection and operating mode published by the device. */
public record Status(boolean online, String mode) { }
