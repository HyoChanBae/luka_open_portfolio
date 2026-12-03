-- Administrators should pause sign-ups and run these statements in order within one session.
-- Keep the existing sequence by using IF NOT EXISTS. CREATE OR REPLACE would recreate it.
SET next_user_key = (
    SELECT COALESCE(MAX(USER_KEY), 0) + 1 FROM LUKA_USER
);
SET sequence_ddl = 'CREATE SEQUENCE IF NOT EXISTS LUKA_USER_KEY_SEQ START = '
                  || $next_user_key || ' INCREMENT = 1';
EXECUTE IMMEDIATE $sequence_ddl;
-- Grant USAGE on LUKA_USER_KEY_SEQ to the application role.
