-- Scenario bot trade history stores the purchase quantity only.
-- Total purchase amount = BUY_PRICE * BUY_QTY
-- Current value = CURRENT_PRICE * BUY_QTY (calculated at query time using BOT_TRADE_CURRENT_INFO)

ALTER TABLE BOT_TRADE_SENARIO
    ADD COLUMN IF NOT EXISTS BUY_QTY NUMBER(18, 4);
