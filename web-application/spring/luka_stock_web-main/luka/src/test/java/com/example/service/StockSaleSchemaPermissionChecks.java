package com.example.service;

import com.example.repository.StockSaleRepository;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.dao.PermissionDeniedDataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Startup must not require table ownership after the owner has applied the schema. */
public class StockSaleSchemaPermissionChecks {
    private static class SchemaJdbc extends JdbcTemplate {
        final int columns;
        final List<String> ddl = new ArrayList<>();
        final List<String> reads = new ArrayList<>();
        SchemaJdbc(int columns) { this.columns = columns; }
        @Override public <T> T queryForObject(String sql, Class<T> type) {
            return type.cast(columns);
        }
        @Override public void execute(String sql) {
            if (columns == 10) throw new AssertionError("Complete schema must never execute CREATE or ALTER");
            ddl.add(sql);
        }
        @Override public List<Map<String, Object>> queryForList(String sql) {
            require(sql.startsWith("SELECT ") && sql.endsWith("WHERE 1=0"), "Only empty reads check access");
            reads.add(sql);
            return List.of();
        }
    }
    public static void main(String[] args) throws Exception {
        SchemaJdbc complete = new SchemaJdbc(10);
        StockSaleRepository runtime = new StockSaleRepository(complete);
        runtime.ensureSchema();
        runtime.ensureSchema();
        require(complete.ddl.isEmpty(), "Repeated startup needs no DDL privileges for a complete schema");
        require(complete.reads.size() == 4, "Each startup verifies both tables are readable");

        for (int count : new int[]{0, 2, 3, 9}) {
            SchemaJdbc incomplete = new SchemaJdbc(count);
            new StockSaleRepository(incomplete).ensureSchema();
            require(incomplete.ddl.size() == 3, "Missing schema still runs owner bootstrap/migration");
            require(incomplete.reads.size() == 2, "New schema must also be readable");
        }

        SchemaJdbc unreadable = new SchemaJdbc(10) {
            @Override public List<Map<String, Object>> queryForList(String sql) {
                throw new PermissionDeniedDataAccessException("SELECT denied", null);
            }
        };
        try {
            new StockSaleRepository(unreadable).ensureSchema();
            throw new AssertionError("Metadata visibility must not hide SELECT permission errors");
        } catch (PermissionDeniedDataAccessException expected) {
            require(unreadable.ddl.isEmpty(), "No DDL retry after permission failure");
        }

        SchemaJdbc unavailable = new SchemaJdbc(0) {
            @Override public <T> T queryForObject(String sql, Class<T> type) {
                throw new DataAccessResourceFailureException("metadata unavailable");
            }
        };
        try {
            new StockSaleRepository(unavailable).ensureSchema();
            throw new AssertionError("Metadata errors must not be treated as missing tables");
        } catch (DataAccessResourceFailureException expected) {
            require(unavailable.ddl.isEmpty(), "No DDL after metadata connection failure");
        }
        System.out.println("StockSaleSchemaPermissionChecks passed: runtime startup, owner migration, permission and metadata failures");
    }
    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
