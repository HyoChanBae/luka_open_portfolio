package com.example.auth;

public record UserAccount(
        long userKey,
        String userId,
        String passwordHash,
        String displayName,
        String status
) {
}
