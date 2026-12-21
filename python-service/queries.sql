-- ============================================================================
-- LeadIQ Python Service — SQL Queries (SQLite)
-- ============================================================================
-- All queries below execute against the relational schema managed by the
-- Python service. They are real SQL — no Python-side filtering is used.
-- Run these with: sqlite3 leadiq_ops.db < queries.sql
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. GROUP BY and COUNT
--    Number of leads per status.
-- ----------------------------------------------------------------------------
SELECT
    status,
    COUNT(*) AS lead_count
FROM leads
GROUP BY status
ORDER BY lead_count DESC;

-- ----------------------------------------------------------------------------
-- 2. GROUP BY and COUNT
--    Number of opportunities per stage, with total pipeline value.
-- ----------------------------------------------------------------------------
SELECT
    stage,
    COUNT(*) AS opp_count,
    SUM(amount) AS total_pipeline_amount
FROM opportunities
GROUP BY stage
ORDER BY opp_count DESC;

-- ----------------------------------------------------------------------------
-- 3. Duplicate email detection using LOWER()
--    Find email addresses (case-insensitive) assigned to more than one lead.
-- ----------------------------------------------------------------------------
SELECT
    LOWER(email) AS email_lower,
    COUNT(*) AS occurrences
FROM leads
GROUP BY LOWER(email)
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;

-- ----------------------------------------------------------------------------
-- 4. LEFT JOIN — identify quotes that have no associated orders.
--    These are quotes that have been issued but never converted into orders.
-- ----------------------------------------------------------------------------
SELECT
    q.quote_id,
    q.opp_id,
    q.list_price,
    q.discount_pct,
    q.net_price,
    q.status
FROM quotes q
LEFT JOIN orders o ON q.quote_id = o.quote_id
WHERE o.order_id IS NULL
ORDER BY q.quote_id;

-- ----------------------------------------------------------------------------
-- 5. LEFT JOIN — identify opportunities that have no quotes yet.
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
WHERE q.quote_id IS NULL
ORDER BY o.opp_id;

-- ----------------------------------------------------------------------------
-- 6. Second-highest opportunity amount.
--    Uses a subquery approach compatible with all SQLite versions.
-- ----------------------------------------------------------------------------
SELECT MAX(amount) AS second_highest_amount
FROM opportunities
WHERE amount < (SELECT MAX(amount) FROM opportunities);

-- Alternative (window function, SQLite 3.25+):
-- SELECT amount AS second_highest_amount
-- FROM (
--     SELECT amount,
--            DENSE_RANK() OVER (ORDER BY amount DESC) AS rnk
--     FROM opportunities
-- )
-- WHERE rnk = 2
-- LIMIT 1;

-- ----------------------------------------------------------------------------
-- 7. INNER JOIN examples
-- ----------------------------------------------------------------------------

-- 7a. Leads INNER JOIN opportunities — leads that have at least one opportunity.
SELECT
    l.lead_id,
    l.name AS lead_name,
    l.email,
    l.company,
    o.opp_id,
    o.stage,
    o.amount,
    o.owner
FROM leads l
INNER JOIN opportunities o ON l.lead_id = o.lead_id
ORDER BY l.lead_id, o.opp_id;

-- 7b. Opportunities INNER JOIN customer_accounts — enrich opportunities with
--     account company name and account owner.
SELECT
    o.opp_id,
    o.stage,
    o.amount,
    o.close_date,
    ca.account_id,
    ca.company AS account_company,
    ca.owner AS account_owner
FROM opportunities o
INNER JOIN customer_accounts ca ON o.account = ca.account_id
ORDER BY o.opp_id;

-- 7c. Quotes INNER JOIN opportunities — show quotes alongside their parent
--     opportunity stage and amount.
SELECT
    q.quote_id,
    q.list_price,
    q.discount_pct,
    q.net_price,
    q.status AS quote_status,
    o.opp_id,
    o.stage AS opportunity_stage,
    o.amount AS opportunity_amount
FROM quotes q
INNER JOIN opportunities o ON q.opp_id = o.opp_id
ORDER BY q.quote_id;

-- 7d. Three-table INNER JOIN — orders with their quote, opportunity, and lead.
SELECT
    ord.order_id,
    ord.order_date,
    ord.status AS order_status,
    q.quote_id,
    q.net_price,
    o.opp_id,
    o.stage AS opportunity_stage,
    l.lead_id,
    l.name AS lead_name
FROM orders ord
INNER JOIN quotes q ON ord.quote_id = q.quote_id
INNER JOIN opportunities o ON q.opp_id = o.opp_id
INNER JOIN leads l ON o.lead_id = l.lead_id
ORDER BY ord.order_id;

-- ----------------------------------------------------------------------------
-- 8. Revenue aggregation
-- ----------------------------------------------------------------------------

-- 8a. Total revenue from accepted quotes.
SELECT
    SUM(net_price) AS total_accepted_revenue,
    COUNT(*) AS accepted_quote_count
FROM quotes
WHERE status = 'accepted';

-- 8b. Revenue grouped by quote status.
SELECT
    status,
    COUNT(*) AS quote_count,
    SUM(net_price) AS total_revenue,
    AVG(net_price) AS average_quote_value
FROM quotes
GROUP BY status
ORDER BY total_revenue DESC;

-- 8c. Revenue from completed orders (quote net_price where order is completed).
SELECT
    SUM(q.net_price) AS completed_order_revenue,
    COUNT(*) AS completed_order_count
FROM orders o
INNER JOIN quotes q ON o.quote_id = q.quote_id
WHERE o.status = 'completed';

-- 8d. Monthly revenue trend from completed orders.
SELECT
    strftime('%Y-%m', o.order_date) AS order_month,
    COUNT(*) AS order_count,
    SUM(q.net_price) AS monthly_revenue
FROM orders o
INNER JOIN quotes q ON o.quote_id = q.quote_id
WHERE o.status = 'completed'
GROUP BY strftime('%Y-%m', o.order_date)
ORDER BY order_month;

-- 8e. Pipeline value by account (sum of open opportunity amounts per account).
SELECT
    ca.account_id,
    ca.company AS account_company,
    COUNT(o.opp_id) AS open_opportunities,
    SUM(o.amount) AS open_pipeline_value
FROM customer_accounts ca
INNER JOIN opportunities o ON ca.account_id = o.account
WHERE o.stage NOT IN ('closed_won', 'closed_lost')
GROUP BY ca.account_id, ca.company
ORDER BY open_pipeline_value DESC;

-- ============================================================================
-- End of queries.sql
-- ============================================================================
