-- ============================================================================
-- LeadIQ Revenue Reconciliation Engine — SQL Queries (SQLite)
-- ============================================================================
-- All queries below execute directly against the relational schema managed by
-- the Python service. They use real SQL JOINs and aggregation — no Python
-- filtering of row data is applied to results.
--
-- Run with: sqlite3 leadiq_ops.db < queries/reconciliation.sql
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Closed Won opportunity revenue
--    Total revenue from opportunities at 'closed_won' stage.
-- ----------------------------------------------------------------------------
SELECT
    COALESCE(SUM(amount), 0) AS total_opportunity_revenue,
    COUNT(*) AS opportunity_count
FROM opportunities
WHERE stage = 'closed_won';

-- ----------------------------------------------------------------------------
-- 2. Activated order revenue
--    Total revenue from activated orders, joined through quotes to capture
--    net_price. Each quote's net_price is counted once (even if it has
--    multiple completed orders); duplicate order references are flagged
--    separately by check 5.
-- ----------------------------------------------------------------------------
SELECT
    COALESCE(SUM(aq.net_price), 0) AS total_order_revenue,
    COUNT(*) AS order_count
FROM (
    SELECT DISTINCT q.quote_id, q.net_price
    FROM quotes q
    INNER JOIN orders o ON q.quote_id = o.quote_id
    WHERE o.status = 'completed'
) aq;

-- ----------------------------------------------------------------------------
-- 3. Closed Won opportunities without orders
--    Opportunities at 'closed_won' stage that have no associated order
--    (through any quote).
-- ----------------------------------------------------------------------------
SELECT
    o.opp_id,
    o.account,
    o.lead_id,
    o.stage,
    o.amount,
    o.owner
FROM opportunities o
LEFT JOIN quotes q ON o.opp_id = q.opp_id
LEFT JOIN orders ord ON q.quote_id = ord.quote_id
WHERE o.stage = 'closed_won'
  AND ord.order_id IS NULL;

-- ----------------------------------------------------------------------------
-- 4. Rejected and draft quotations
--    Quotes that are in 'rejected' or 'draft' status and have therefore not
--    been converted to an activated order.
-- ----------------------------------------------------------------------------
SELECT
    quote_id,
    opp_id,
    list_price,
    discount_pct,
    net_price,
    status
FROM quotes
WHERE status IN ('rejected', 'draft');

-- ----------------------------------------------------------------------------
-- 5. Duplicate order references
--    Quotes referenced by more than one order (duplicate order reference).
-- ----------------------------------------------------------------------------
SELECT
    quote_id,
    COUNT(*) AS order_count
FROM orders
GROUP BY quote_id
HAVING COUNT(*) > 1;

-- ----------------------------------------------------------------------------
-- 6. Revenue discrepancies
--    For each Closed Won opportunity, compare its amount against the sum of
--    net_price from quotes that have at least one completed (activated) order.
--    Discrepancy = opportunity amount − activated order revenue.
-- ----------------------------------------------------------------------------
WITH activated_quotes AS (
    SELECT DISTINCT q.opp_id, q.quote_id, q.net_price
    FROM quotes q
    INNER JOIN orders o ON q.quote_id = o.quote_id
    WHERE o.status = 'completed'
)
SELECT
    o.opp_id,
    o.amount AS opportunity_amount,
    COALESCE(SUM(aq.net_price), 0) AS activated_order_revenue,
    (o.amount - COALESCE(SUM(aq.net_price), 0)) AS discrepancy_amount
FROM opportunities o
LEFT JOIN activated_quotes aq ON o.opp_id = aq.opp_id
WHERE o.stage = 'closed_won'
GROUP BY o.opp_id, o.amount
HAVING o.amount <> COALESCE(SUM(aq.net_price), 0);

-- ----------------------------------------------------------------------------
-- 7. Aggregate reconciliation summary (single run)
--    Combines headline totals for a quick reconciliation snapshot.
-- ----------------------------------------------------------------------------
SELECT
    (SELECT COALESCE(SUM(amount), 0) FROM opportunities WHERE stage = 'closed_won')
        AS closed_won_revenue,
    (SELECT COUNT(*) FROM opportunities WHERE stage = 'closed_won')
        AS closed_won_count,
    (SELECT COALESCE(SUM(q.net_price), 0)
     FROM orders o
     INNER JOIN quotes q ON o.quote_id = q.quote_id
     WHERE o.status = 'completed')
        AS activated_order_revenue,
    (SELECT COUNT(DISTINCT o.order_id)
     FROM orders o
     INNER JOIN quotes q ON o.quote_id = q.quote_id
     WHERE o.status = 'completed')
        AS activated_order_count,
    (SELECT COUNT(*)
     FROM opportunities o
     LEFT JOIN quotes q ON o.opp_id = q.opp_id
     LEFT JOIN orders ord ON q.quote_id = ord.quote_id
     WHERE o.stage = 'closed_won' AND ord.order_id IS NULL)
        AS closed_won_without_order_count,
    (SELECT COUNT(*) FROM quotes WHERE status IN ('rejected', 'draft'))
        AS rejected_or_draft_quote_count,
    (SELECT COUNT(*) FROM (
        SELECT quote_id FROM orders GROUP BY quote_id HAVING COUNT(*) > 1
    ))
        AS duplicate_order_reference_count;

-- ============================================================================
-- End of queries/reconciliation.sql
-- ============================================================================
