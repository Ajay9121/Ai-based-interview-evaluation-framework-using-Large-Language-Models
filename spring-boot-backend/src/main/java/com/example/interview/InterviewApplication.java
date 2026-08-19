package com.example.interview;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableAsync;

import java.io.File;

@SpringBootApplication
@EnableAsync
public class InterviewApplication {
    public static void main(String[] args) {
        // Automatically ensure SQLite DB directory and Upload directory exist before Flyway/DataSource start
        try {
            String dbPath = System.getenv("SQLITE_DB_PATH");
            if (dbPath == null || dbPath.isBlank()) {
                dbPath = System.getProperty("SQLITE_DB_PATH", "data/interview.db");
            }
            File dbFile = new File(dbPath);
            File parentDir = dbFile.getParentFile();
            if (parentDir != null && !parentDir.exists()) {
                parentDir.mkdirs();
            }

            String uploadDir = System.getenv("UPLOAD_DIR");
            if (uploadDir == null || uploadDir.isBlank()) {
                uploadDir = System.getProperty("UPLOAD_DIR", "uploads");
            }
            new File(uploadDir).mkdirs();
        } catch (Exception e) {
            System.err.println("Warning: could not create initial directories: " + e.getMessage());
        }

        SpringApplication.run(InterviewApplication.class, args);
    }
}
