-- Run with the application table owner's role. Existing holdings are not migrated or rewritten.
-- Grant SELECT and UPDATE on STOCK_SALE_MUTATION_LOCK and SELECT and INSERT on STOCK_SALE_LEDGER to the application role.
-- One row serializes sales and ordinary holding edits across application instances.
CREATE TABLE IF NOT EXISTS STOCK_SALE_MUTATION_LOCK AS
SELECT 1 AS LOCK_ID, 0::NUMBER(38,0) AS VERSION, 0::NUMBER(38,0) AS MAX_HOLDING_ID;
-- Snowflake disallows DEFAULT with ADD COLUMN IF NOT EXISTS.
-- Existing tables receive NULL, handled by COALESCE in the ID allocation updates.
ALTER TABLE STOCK_SALE_MUTATION_LOCK
ADD COLUMN IF NOT EXISTS MAX_HOLDING_ID NUMBER(38,0);

-- The immutable JSON retains every consumed lot, including its original cost and registration time.
CREATE TABLE IF NOT EXISTS STOCK_SALE_LEDGER (
    SALE_ID VARCHAR(36) NOT NULL,
    USER_ID VARCHAR(100) NOT NULL,
    ACCOUNT_DIV VARCHAR(20) NOT NULL,
    REQUEST_ID VARCHAR(36) NOT NULL,
    REQUEST_FINGERPRINT VARCHAR(64) NOT NULL,
    RECORDED_AT TIMESTAMP_NTZ NOT NULL,
    SALE_JSON VARCHAR NOT NULL
);
