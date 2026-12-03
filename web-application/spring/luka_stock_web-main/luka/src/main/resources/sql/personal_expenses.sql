-- Run this script with the same Snowflake account and role as the application.
-- Track personal expenses by signed-in user and keep them separate from investment principal.
CREATE TABLE IF NOT EXISTS PERSONAL_EXPENSES (
    EXPENSE_ID VARCHAR(36) NOT NULL,
    USER_ID VARCHAR(100) NOT NULL,
    DESCRIPTION VARCHAR(500) NOT NULL,
    AMOUNT_KRW NUMBER(18, 0) NOT NULL,
    EXPENSE_DATE DATE NOT NULL,
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
