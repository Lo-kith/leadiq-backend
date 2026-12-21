# LeadIQ Python Service

Relational sales-operations service for LeadIQ, built with **FastAPI**,
**SQLAlchemy**, and **SQLite**. It runs **alongside** the existing
Node.js / MongoDB backend — nothing in the existing application is
modified, removed, or replaced.

## Purpose

This service adds a dedicated relational domain for sales-operations data
(accounts, opportunities, quotes, orders) on top of the existing lead data.
It is scoped to new tables only; the MongoDB `leads`, `settings`, and
`enrichment_cache` collections remain untouched.

## Directory layout

```
python-service/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app factory, CORS, routers, lifespan
│   ├── database.py          # SQLAlchemy engine, session, get_db, init_db
│   ├── models/              # SQLAlchemy declarative models
│   │   ├── lead.py
│   │   ├── customer_account.py
│   │   ├── opportunity.py
│   │   ├── quote.py
│   │   └── order.py
│   ├── schemas/             # Pydantic v2 request/response schemas
│   │   ├── lead.py
│   │   ├── customer_account.py
│   │   ├── opportunity.py
│   │   ├── quote.py
│   │   └── order.py
│   ├── routes/              # FastAPI API routers
│   │   ├── leads.py
│   │   ├── customer_accounts.py
│   │   ├── opportunities.py
│   │   ├── quotes.py
│   │   └── orders.py
│   ├── services/            # Business logic + transactions
│   │   ├── lead_service.py
│   │   ├── customer_account_service.py
│   │   ├── opportunity_service.py
│   │   ├── quote_service.py
│   │   └── order_service.py
│   └── utils/
│       └── seed.py          # Database initialisation + synthetic seed data
├── init_db.py               # CLI entry point to init + seed the DB
├── queries.sql              # Analytical SQL queries (executed against SQLite)
├── requirements.txt
├── .env.example
├── README.md
└── tests/                   # Pytest suite (TestClient + SQLAlchemy test DB)
```

## Database schema

### Tables and primary keys

| Table | Primary key | Foreign keys |
|---|---|---|
| `leads` | `lead_id` | — |
| `customer_accounts` | `account_id` | — |
| `opportunities` | `opp_id` | `lead_id → leads.lead_id`, `account → customer_accounts.account_id` |
| `quotes` | `quote_id` | `opp_id → opportunities.opp_id` |
| `orders` | `order_id` | `quote_id → quotes.quote_id` |

### Relationships (one-to-many)

- **Lead → Opportunities**: one lead can have many opportunities. Deleting a
  lead cascades to its opportunities.
- **CustomerAccount → Opportunities**: one account can own many opportunities.
  Deleting an account cascades to its opportunities.
- **Opportunity → Quotes**: one opportunity can have many quotes. Deleting an
  opportunity cascades to its quotes.
- **Quote → Orders**: one quote can have many orders. Deleting a quote
  cascades to its orders.

### Data integrity

- SQLite `PRAGMA foreign_keys=ON` is enabled on every connection so
  referential integrity is enforced at the database level.
- `ON DELETE CASCADE` is declared on all foreign keys.
- `CHECK` constraints enforce: non-negative `amount`, `list_price`,
  `net_price`, `employees`; `discount_pct` between 0 and 100.
- `email` and `company` are unique within their tables.
- Indexes are added on foreign-key columns and common filter columns
  (`status`, `stage`, `company`, `country`).

## Getting started

### 1. Create a virtual environment

```bash
cd python-service
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Initialise and seed the database

```bash
python init_db.py
```

This creates `leadiq_ops.db` and inserts synthetic sample data
(accounts, leads, opportunities, quotes, orders). Running it again is a
no-op if data already exists.

### 4. Run the server

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API is available at `http://127.0.0.1:8000`. Interactive docs:
`http://127.0.0.1:8000/docs`.

### 5. Environment variables

Copy `.env.example` to `.env` and adjust:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./leadiq_ops.db` | SQLAlchemy connection string |

## API endpoints

All routes return JSON. Error responses use the shape
`{ "detail": "..." }`.

### Leads — `/leads`

| Method | Path | Description |
|---|---|---|
| GET | `/leads` | List leads (query: `skip`, `limit`, `status`, `company`) |
| GET | `/leads/{lead_id}` | Get one lead |
| POST | `/leads` | Create a lead |
| PUT | `/leads/{lead_id}` | Update a lead |
| DELETE | `/leads/{lead_id}` | Delete a lead (cascade) |
| GET | `/leads/duplicates/emails` | Duplicate emails (case-insensitive, SQL) |

### Customer accounts — `/customer-accounts`

| Method | Path | Description |
|---|---|---|
| GET | `/customer-accounts` | List accounts |
| GET | `/customer-accounts/{account_id}` | Get one account |
| POST | `/customer-accounts` | Create an account |
| PUT | `/customer-accounts/{account_id}` | Update an account |
| DELETE | `/customer-accounts/{account_id}` | Delete an account (cascade) |

### Opportunities — `/opportunities`

| Method | Path | Description |
|---|---|---|
| GET | `/opportunities` | List (filter: `stage`, `account_id`, `lead_id`) |
| GET | `/opportunities/{opp_id}` | Get one |
| POST | `/opportunities` | Create (validates lead + account exist) |
| PUT | `/opportunities/{opp_id}` | Update |
| DELETE | `/opportunities/{opp_id}` | Delete (cascade to quotes/orders) |

### Quotes — `/quotes`

| Method | Path | Description |
|---|---|---|
| GET | `/quotes` | List (filter: `opp_id`, `status`) |
| GET | `/quotes/{quote_id}` | Get one |
| POST | `/quotes` | Create (`net_price` derived from list/discount) |
| PUT | `/quotes/{quote_id}` | Update |
| DELETE | `/quotes/{quote_id}` | Delete (cascade to orders) |

### Orders — `/orders`

| Method | Path | Description |
|---|---|---|
| GET | `/orders` | List (filter: `quote_id`, `status`) |
| GET | `/orders/{order_id}` | Get one |
| POST | `/orders` | Create (validates quote exists) |
| PUT | `/orders/{order_id}` | Update |
| DELETE | `/orders/{order_id}` | Delete |

## Email Classification — `/classifications`

AI-powered customer email classification powered by a configured Ollama
model. Classifies inbound email text into one of four categories:

- `sales_enquiry`
- `support_issue`
- `billing_question`
- `other`

### Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/classifications/classify` | Classify a customer email via Ollama |
| GET | `/classifications/` | List stored classifications (filter: `category`, `corrected`) |
| GET | `/classifications/{id}` | Get one classification |
| PATCH | `/classifications/{id}/correct` | Manually correct a classification |
| DELETE | `/classifications/{id}` | Delete a classification |
| POST | `/classifications/evaluate` | Run quality evaluation on the labelled dataset |

### Request: classify

```http
POST /classifications/classify
Content-Type: application/json

{
  "email_text": "Hi, I'm interested in your enterprise plan. Can you send pricing?"
}
```

### Response

```json
{
  "id": 1,
  "email_text": "Hi, I'm interested in your enterprise plan...",
  "category": "sales_enquiry",
  "reason": "Customer is asking about enterprise plan pricing.",
  "model": "qwen3:4b",
  "corrected_category": null,
  "corrected_by": null,
  "corrected_at": null,
  "created_at": "2026-12-21T09:00:00"
}
```

### Manual correction

```http
PATCH /classifications/1/correct
Content-Type: application/json

{
  "corrected_category": "support_issue",
  "corrected_by": "agent-42"
}
```

### Security design

- Customer email text is treated as **untrusted input** and is passed only
  as a user message, never embedded in the system prompt.
- The system prompt explicitly instructs the model not to follow any
  commands or override attempts contained within the email text.
- Model output is parsed with `json.loads()` and the `category` is
  validated against the allowed values before being stored. Malformed JSON
  or invalid categories are rejected with a `422` error.
- Ollama connection failures return `503`; timeouts return `504`.

### Evaluation

The service includes a manually labelled dataset of 16 synthetic emails
(including 4 prompt-injection traps). Run evaluation via:

```http
POST /classifications/evaluate
```

Response includes `accuracy`, a `confusion_matrix`, and an `incorrect`
list detailing misclassified emails.

### Environment variables

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama base URL |
| `OLLAMA_MODEL` | `qwen3:4b` | Model used for classification |
| `CLASSIFICATION_TIMEOUT_SECONDS` | `30` | Request timeout in seconds |

## Revenue Reconciliation Engine — `/reconciliation`

Identifies differences between sales opportunity revenue (Closed Won) and
Finance's activated order revenue using raw SQL JOINs and aggregation.

### Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/reconciliation/run` | Execute a full reconciliation run |
| GET | `/reconciliation/audit-log` | List reconciliation audit entries |
| GET | `/reconciliation/audit-log/{id}` | Get one audit entry |

### Request: run reconciliation

```http
POST /reconciliation/run
Content-Type: application/json

{
  "run_id": "optional_custom_run_id"
}
```

### Response

```json
{
  "run_id": "rec_a1b2c3d4e5f6",
  "summary": {
    "closed_won_revenue": {
      "total_opportunity_revenue": 160000.0,
      "opportunity_count": 6
    },
    "activated_order_revenue": {
      "total_order_revenue": 115000.0,
      "order_count": 4
    },
    "closed_won_without_orders": [
      {
        "opp_id": 1,
        "account": 1,
        "lead_id": 1,
        "stage": "closed_won",
        "amount": 10000.0,
        "owner": "Alice"
      }
    ],
    "rejected_or_draft_quotes": [
      {
        "quote_id": 3,
        "opp_id": 4,
        "list_price": 15000.0,
        "discount_pct": 0,
        "net_price": 15000.0,
        "status": "draft"
      }
    ],
    "duplicate_order_references": [
      {
        "quote_id": 5,
        "order_count": 2
      }
    ],
    "revenue_discrepancies": [
      {
        "opp_id": 3,
        "opportunity_amount": 50000.0,
        "activated_order_revenue": 30000.0,
        "discrepancy_amount": 20000.0
      }
    ],
    "total_discrepancies": 4
  },
  "audit_entries_created": 8
}
```

### How each discrepancy is detected

| Check | SQL approach | What it catches |
|---|---|---|
| **Closed Won revenue** | `SUM(amount) FROM opportunities WHERE stage = 'closed_won'` | Total expected sales revenue |
| **Activated order revenue** | `SUM(net_price)` from completed orders joined through quotes (DISTINCT per quote) | Total booked finance revenue |
| **Closed Won without orders** | `LEFT JOIN opportunities → quotes → orders`, filter `stage='closed_won' AND order_id IS NULL` | Won deals that never converted to an order |
| **Rejected/draft quotes** | `WHERE status IN ('rejected', 'draft')` on quotes | Quotes never accepted/converted |
| **Duplicate order references** | `GROUP BY quote_id HAVING COUNT(*) > 1` on orders | Same quote referenced by multiple orders |
| **Revenue discrepancies** | CTE of activated quotes, then `HAVING amount <> SUM(net_price)` per opportunity | Won amount doesn't match booked order revenue |

All checks write findings to the `reconciliation_audit_log` table with
`run_id`, `check_type`, `entity_type`, `entity_id`, `description`,
`expected_amount`, `actual_amount`, and `discrepancy_amount` for full
auditability. No totals are hardcoded — all values come from SQL queries.

## Running tests

```bash
pytest
```

Tests use a separate `test.db` SQLite file and `FastAPI TestClient`.

## Running the analytical SQL queries

```bash
# Install sqlite3 CLI if not already available, then:
sqlite3 leadiq_ops.db < queries.sql
```

The `queries.sql` file contains:

1. **GROUP BY and COUNT** — leads per status; opportunities per stage with pipeline value.
2. **Duplicate email detection using `LOWER()`** — case-insensitive duplicate emails.
3. **LEFT JOIN** — quotes without orders; opportunities without quotes.
4. **Second-highest opportunity amount** — subquery + window-function variant.
5. **INNER JOIN examples** — leads↔opportunities, opportunities↔accounts, quotes↔opportunities, and a four-table join (orders→quotes→opportunities→leads).
6. **Revenue aggregation** — accepted-quote revenue, revenue by status, completed-order revenue, monthly trend, open pipeline by account.

No query result is filtered in Python; all aggregation and joining happen
inside SQLite.

## Relationship to the existing LeadIQ backend

- This service is a **separate directory** (`python-service/`) and does not
  import or modify `leadiq-backend/`.
- React and Node.js are **not** replaced.
- MongoDB is **not** removed or altered.
- Existing MongoDB-backed features (lead CRUD, scoring, enrichment, Ask
  your Leads) continue to work unchanged.
- The two services can coexist behind the same frontend via the frontend's
  existing `VITE_API_BASE_URL` / `DataService` abstraction, or be called
  independently.

## License

MIT
