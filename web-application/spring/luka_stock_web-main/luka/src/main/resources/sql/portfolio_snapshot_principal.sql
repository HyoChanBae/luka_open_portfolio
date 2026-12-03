-- Keep total principal in a separate table when saving a snapshot. The application also creates this table at startup.
-- Preserve the existing snapshot table and store principal amounts only when recorded.
CREATE TABLE IF NOT EXISTS PORTFOLIO_SNAPSHOT_PRINCIPAL (
    SNAPSHOT_ID NUMBER(38, 0) NOT NULL,
    USER_ID VARCHAR(100) NOT NULL,
    ACCOUNT_DIV VARCHAR(20) NOT NULL,
    PRINCIPAL_KRW NUMBER(38, 2),
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
