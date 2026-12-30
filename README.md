# Orders API · Python & Pytest

An independent QA engineering portfolio case study. This first milestone supplies a real, local FastAPI service backed by SQLite. The subsequent milestones add an independent Pytest automation suite, test coverage, CI, and published evidence.

## Run the API

Requires Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Explore the interactive OpenAPI documentation at http://127.0.0.1:8000/docs or the JSON contract at http://127.0.0.1:8000/openapi.json. The database is initialized at startup and defaults to `orders.sqlite3` in the current directory. Set `ORDERS_DB_PATH` to a writable SQLite file path to isolate a run or use a different database. The file persists across restarts. Stop Uvicorn with Ctrl+C.

## API contract

| Method | Route | Successful status | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | 200 | Check service availability |
| POST | `/orders` | 201 | Create a pending order |
| GET | `/orders` | 200 | List orders, sorted by ID |
| GET | `/orders/{order_id}` | 200 | Retrieve one order |
| PATCH | `/orders/{order_id}` | 200 | Update quantity while pending |
| PATCH | `/orders/{order_id}/status` | 200 | Apply an allowed status transition |
| DELETE | `/orders/{order_id}` | 204 | Delete a pending order |

Create an order with synthetic data:

```bash
curl -X POST http://127.0.0.1:8000/orders \
  -H 'Content-Type: application/json' \
  -d '{"product":"Training bottle","quantity":2,"unit_price_cents":1250}'
```

The response includes the generated integer ID, submitted product and quantity, unit price, `total_cents: 2500`, and `status: "pending"`.

### Business rules

- Product names must contain 1–100 characters after trimming whitespace.
- Quantity is a strict integer in the range 1–100; unit price is a strict integer in the range 1–1,000,000 cents. Totals are calculated by the service using integer arithmetic; callers cannot provide totals, IDs or initial status.
- Pending orders may be confirmed or cancelled; confirmed orders may be shipped or cancelled. Shipped and cancelled orders are terminal. Repeating a status or skipping a transition is rejected.
- Only pending orders may be edited or deleted. Quantity is the only editable field in this milestone.
- A missing order returns 404; illegal state operations return 409; invalid request input returns 422. Errors do not change stored orders.

## Project layout

- `app/main.py` — API routes, request/response models, order rules and SQLite persistence.
- `requirements.txt` — pinned direct runtime dependencies.

## Scope and limitations

Local educational service with synthetic data only; no credentials, real customer data, payment processing, authentication, or production deployment. Do not expose the service publicly. The health endpoint confirms process availability, not complete database readiness. Direct dependencies are pinned; a transitive lockfile and test dependencies are deferred. The Pytest framework, comprehensive automation, GitHub Actions and portfolio integration are not delivered in this milestone.
