-- Store long-term investment goals. Run this script as the table owner.
-- Apply this migration manually. It leaves existing holding and snapshot tables intact.
-- Goals apply only to long-term holdings (LONG) in real accounts (REAL) on the All Accounts tab.
-- The server derives STOCK_KEY by hashing the stock identity and currency with SHA-256.
-- Purchase lots for the same stock share one goal per currency.
-- A NULL TARGET_QUANTITY or TARGET_YEARS means the value is unset. Omit existing sample data from the migration.
-- The application writes UPDATED_AT in Asia/Seoul. Leave this column without a DEFAULT and avoid runtime ALTER.

CREATE TABLE IF NOT EXISTS LONG_INVESTMENT_STOCK_GOALS (
    USER_ID VARCHAR(100) NOT NULL,
    STOCK_KEY VARCHAR(64) NOT NULL,
    TARGET_QUANTITY NUMBER(28,8),
    TARGET_YEARS NUMBER(4,0),
    SECTOR VARCHAR(100),
    MEMO VARCHAR(2000),
    UPDATED_AT TIMESTAMP_NTZ NOT NULL,
    CONSTRAINT PK_LONG_INVESTMENT_STOCK_GOALS PRIMARY KEY (USER_ID, STOCK_KEY)
);

CREATE TABLE IF NOT EXISTS LONG_INVESTMENT_PORTFOLIO_GOALS (
    USER_ID VARCHAR(100) NOT NULL,
    TARGET_QUANTITY NUMBER(28,8),
    TARGET_YEARS NUMBER(4,0),
    UPDATED_AT TIMESTAMP_NTZ NOT NULL,
    CONSTRAINT PK_LONG_INVESTMENT_PORTFOLIO_GOALS PRIMARY KEY (USER_ID)
);

-- Primary key constraints on standard Snowflake tables are informational.
-- The application uses MERGE per user and stock, then reads the row with the latest UPDATED_AT.
-- Grant SELECT, INSERT and UPDATE on both tables to the application role.
