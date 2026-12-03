package com.example.config;

import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;

import javax.sql.DataSource;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

public class SnowflakeDataSourceFactory {

    public DataSource create(String driver,
                             String url,
                             String user,
                             String privateKeyFile,
                             String privateKeyPassword) {

        Path keyFile = resolvePrivateKey(privateKeyFile);

        HikariConfig config = new HikariConfig();

        config.setPoolName("snowflake");
        config.setDriverClassName(driver);
        config.setJdbcUrl(url);
        config.setUsername(user);

        // Snowflake private key
        config.addDataSourceProperty(
                "private_key_file",
                keyFile.toString()
        );

        if (privateKeyPassword != null
                && !privateKeyPassword.isBlank()
                && isEncryptedKey(keyFile)) {

            config.addDataSourceProperty(
                    "private_key_file_pwd",
                    privateKeyPassword
            );
        }

        config.setMaximumPoolSize(5);
        config.setMinimumIdle(0);
        config.setConnectionTimeout(30_000);

        config.setConnectionTestQuery(
                "SELECT CURRENT_VERSION()"
        );

        return new HikariDataSource(config);
    }

    private static boolean isEncryptedKey(Path keyFile) {
        try {
            String header = Files.readString(keyFile);
            return header.contains("ENCRYPTED");
        } catch (IOException ex) {
            return false;
        }
    }

    static Path resolvePrivateKey(String configured) {
        if (configured == null || configured.isBlank()) {
            throw new IllegalArgumentException("SNOWFLAKE_PRIVATE_KEY_FILE is required.");
        }
        Path keyFile = Path.of(configured).toAbsolutePath().normalize();
        if (!Files.isRegularFile(keyFile) || !Files.isReadable(keyFile)) {
            throw new IllegalArgumentException("SNOWFLAKE_PRIVATE_KEY_FILE must reference a readable file.");
        }
        return keyFile;
    }
}
