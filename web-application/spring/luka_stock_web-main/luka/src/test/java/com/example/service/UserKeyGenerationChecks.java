package com.example.service;

import com.example.repository.UserRepository;
import org.springframework.jdbc.core.JdbcTemplate;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;
import java.util.stream.IntStream;

public class UserKeyGenerationChecks {
    private static class FakeJdbc extends JdbcTemplate {
        final AtomicLong sequence = new AtomicLong(101);
        final java.util.Set<Long> inserted = ConcurrentHashMap.newKeySet();
        boolean failNext;
        @Override public <T> T queryForObject(String sql, Class<T> type) {
            if (!sql.equals("SELECT LUKA_USER_KEY_SEQ.NEXTVAL")) throw new AssertionError("Signup must only consume the provisioned sequence");
            if (failNext) throw new org.springframework.dao.DataAccessResourceFailureException("sequence unavailable");
            return type.cast(sequence.getAndIncrement());
        }
        @Override public void execute(String sql) {
            throw new AssertionError("Signup must not execute DDL");
        }
        @Override public int update(String sql, Object... args) {
            if (!sql.contains("(USER_KEY, USER_ID") || !sql.contains("CURRENT_TIMESTAMP()"))
                throw new AssertionError("Missing explicit member key or registration timestamp");
            if (!inserted.add((Long)args[0])) throw new AssertionError("Duplicate member key");
            if (args.length != 5 || !"id".equals(args[1]) || args[4] != null)
                throw new AssertionError("Bound signup fields changed");
            return 1;
        }
    }
    public static void main(String[] args) {
        var jdbc = new FakeJdbc();
        var repository = new UserRepository(jdbc);
        IntStream.range(0, 100).parallel().forEach(i -> repository.insert("id", "hash", "name", null));
        if (jdbc.inserted.size() != 100)
            throw new AssertionError("Sequence must allocate distinct concurrent keys");
        var failing = new FakeJdbc(); failing.failNext = true;
        var retrying = new UserRepository(failing);
        try { retrying.insert("id", "hash", "name", null); throw new AssertionError("Expected sequence failure"); }
        catch (org.springframework.dao.DataAccessException expected) { }
        if (!failing.inserted.isEmpty()) throw new AssertionError("Sequence failure must not insert a user");
        failing.failNext = false;
        retrying.insert("id", "hash", "name", null);
        if (failing.inserted.size() != 1) throw new AssertionError("Failed allocation must be retriable");
        System.out.println("UserKeyGenerationChecks passed");
    }
}
