package com.example.interview.config;

import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;

import javax.sql.DataSource;
import java.net.URI;

@Configuration
@Slf4j
public class DatabaseConfig {

    @Bean
    @Primary
    public DataSource dataSource() {
        String databaseUrl = System.getenv("DATABASE_URL");
        if (databaseUrl == null || databaseUrl.isBlank()) {
            databaseUrl = System.getenv("SPRING_DATASOURCE_URL");
        }
        if (databaseUrl == null || databaseUrl.isBlank()) {
            databaseUrl = System.getProperty("DATABASE_URL");
        }

        // 1. PostgreSQL (Render / Cloud Deployment)
        if (databaseUrl != null && (databaseUrl.startsWith("postgres://") || databaseUrl.startsWith("postgresql://") || databaseUrl.startsWith("jdbc:postgresql://"))) {
            log.info("Configuring PostgreSQL DataSource from DATABASE_URL");
            return createPostgreSqlDataSource(databaseUrl);
        }

        // 2. Default: SQLite (Local Development)
        String sqlitePath = System.getenv("SQLITE_DB_PATH");
        if (sqlitePath == null || sqlitePath.isBlank()) {
            sqlitePath = System.getProperty("SQLITE_DB_PATH", "data/interview.db");
        }
        log.info("Configuring SQLite DataSource at: {}", sqlitePath);
        return createSqliteDataSource(sqlitePath);
    }

    private DataSource createPostgreSqlDataSource(String url) {
        HikariConfig config = new HikariConfig();

        if (url.startsWith("jdbc:postgresql://")) {
            config.setJdbcUrl(url);
            String username = System.getenv("SPRING_DATASOURCE_USERNAME");
            String password = System.getenv("SPRING_DATASOURCE_PASSWORD");
            if (username != null) config.setUsername(username);
            if (password != null) config.setPassword(password);
        } else {
            try {
                // Parse standard URL: postgresql://user:pass@host:port/dbname
                String cleanUriStr = url.replaceFirst("^postgresql://", "http://").replaceFirst("^postgres://", "http://");
                URI uri = new URI(cleanUriStr);

                String host = uri.getHost();
                int port = uri.getPort() != -1 ? uri.getPort() : 5432;
                String path = uri.getPath(); // e.g. /aiinterview_sg1x
                String query = uri.getQuery();

                String jdbcUrl = "jdbc:postgresql://" + host + ":" + port + path + (query != null ? "?" + query : "");
                config.setJdbcUrl(jdbcUrl);

                if (uri.getUserInfo() != null) {
                    String[] userInfo = uri.getUserInfo().split(":", 2);
                    config.setUsername(userInfo[0]);
                    if (userInfo.length > 1) {
                        config.setPassword(userInfo[1]);
                    }
                }
            } catch (Exception e) {
                log.warn("Could not parse URI structure, using raw URL with jdbc: prefix: {}", e.getMessage());
                config.setJdbcUrl("jdbc:" + url);
            }
        }

        config.setDriverClassName("org.postgresql.Driver");
        config.setMaximumPoolSize(10);
        config.setMinimumIdle(2);
        config.setConnectionTimeout(30000);
        config.setIdleTimeout(600000);
        config.setMaxLifetime(1800000);

        return new HikariDataSource(config);
    }

    private DataSource createSqliteDataSource(String path) {
        HikariConfig config = new HikariConfig();
        config.setJdbcUrl("jdbc:sqlite:" + path);
        config.setDriverClassName("org.sqlite.JDBC");
        config.setMaximumPoolSize(1);
        config.setConnectionTimeout(30000);
        return new HikariDataSource(config);
    }
}
