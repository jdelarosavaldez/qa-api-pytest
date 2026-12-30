# Orders API · Python & Pytest

An independent QA engineering portfolio case study. A real, local FastAPI service backed by SQLite and an independent Pytest API suite using the API Client Pattern and executable BDD business scenarios. The suite sends actual HTTP requests to Uvicorn; it does not mock the API or inspect database internals.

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

## Run the API tests

With the virtual environment activated, install the test dependencies and run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m pytest -m smoke
python -m pytest -m bdd
python -m pytest -m contract
python -m pytest --junitxml=reports/junit.xml
```

There is no need to start the API manually. Each test starts Uvicorn on a
temporary loopback port, uses an independent SQLite database under Pytest's
temporary directory, and shuts down the server afterwards. The persistence test
explicitly stops and restarts the server with the same database. No production
services, credentials, or external network access are required to run the tests
after installing dependencies. Generated reports and databases are ignored by Git.

### Framework design

The application and test framework are intentionally independent:

```text
Gherkin feature / Pytest test
        ↓
Step definitions / fixtures
        ↓
Resource clients (OrdersClient, HealthClient)
        ↓
HTTPX transport → Uvicorn / FastAPI → SQLite
```

Resource clients encapsulate routes and HTTP verbs; they receive an injected
HTTPX transport and return raw responses. They do not assert status codes or
coerce payloads, so tests can intentionally send invalid data and inspect error
responses. Assertions belong to the test and BDD step layers.

The business lifecycle uses `pytest-bdd` and Gherkin Scenario Outlines;
contract validation and persistence remain direct parametrized Pytest tests.
This is an API equivalent of separating interactions from assertions in UI
automation, not a Page Object Model. It is not claimed to be TDD: the application
was implemented before this suite.

### Test coverage

| Marker | What it checks |
| --- | --- |
| `smoke` | Availability, CRUD, totals, and valid status lifecycles |
| `contract` | JSON response shape, required fields, strict types, boundary values, extra fields, and 404/422 errors |
| `business` | Allowed and forbidden status transitions, immutability, and 409 errors |
| `bdd` | Executable Given/When/Then business scenarios (14 cases) |
| `persistence` | Data survives a full server stop and restart |

Markers may overlap. The suite contains 60 collected cases: 14 executable BDD
cases and 46 direct Pytest cases, including parametrized positive and negative scenarios. This is behavioral test coverage, not a
statement of code-coverage percentage.

## Continuous integration

[![API Quality Checks](https://github.com/jdelarosavaldez/qa-api-pytest/actions/workflows/api-tests.yml/badge.svg?branch=main)](https://github.com/jdelarosavaldez/qa-api-pytest/actions/workflows/api-tests.yml)

The GitHub Actions workflow runs the complete suite on every pull request targeting
`main` and every push to `main`. After the workflow is on the default branch,
it can also be started manually in Actions. It uses Ubuntu 24.04 and Python 3.12,
caches pip downloads, and installs the pinned direct test/runtime dependencies.

- A failed test or warning fails the job (no `continue-on-error`).
- The workflow publishes a test-count table in the run's Summary and uploads
  `reports/junit.xml` as a downloadable artifact, including on test failures.
  If setup fails before tests start, there is no test report.
- Artifacts expire after 30 days; the XML file is not committed.
- The workflow uses read-only repository access and SHA-pinned official actions.
- The API is started by the existing fixture on loopback; no deployed service,
  credentials, or separate database service are required.

CI is a test quality check, not a deployment or enforced merge protection.
Repository branch-protection settings are independent.

## Project layout

- `app/main.py` — API routes, request/response models, order rules and SQLite persistence.
- `requirements.txt` — pinned direct runtime dependencies.
- `requirements-dev.txt` — pinned direct test dependencies.
- `pytest.ini` — discovery and marker configuration.
- `.github/workflows/api-tests.yml` — automated CI test and report workflow.
- `scripts/summarize_junit.py` — JUnit-to-Markdown test summary.
- `framework/clients/` — reusable transport and resource-specific API clients.
- `tests/conftest.py` — isolated live HTTP server and reusable fixtures.
- `tests/smoke/`, `tests/contract/`, `tests/persistence/` — direct Pytest tests.
- `tests/features/` — Gherkin business requirements.
- `tests/step_definitions/` — executable mapping from Gherkin steps to resource clients.

## Scope and limitations

Local educational service with synthetic data only; no credentials, real customer data, payment processing, authentication, or production deployment. Do not expose the service publicly. The health endpoint confirms process availability, not complete database readiness. Direct dependencies are pinned; a transitive lockfile is deferred. Tests currently exercise the local API over loopback, not a remote deployment. Authentication, performance, security and concurrency testing, deployment, and portfolio integration are outside this milestone.
