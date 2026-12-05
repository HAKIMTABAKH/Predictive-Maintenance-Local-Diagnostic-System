package org.projet10.ui;

import javafx.application.Application;
import javafx.scene.Scene;
import javafx.scene.control.Label;
import javafx.scene.layout.StackPane;
import javafx.stage.Stage;

/** Minimal Phase 0 JavaFX shell. */
public final class DashboardApp extends Application {
    @Override
    public void start(Stage stage) {
        stage.setTitle("Projet 10 Dashboard");
        stage.setScene(new Scene(new StackPane(new Label("Projet 10 Dashboard")), 480, 240));
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}
