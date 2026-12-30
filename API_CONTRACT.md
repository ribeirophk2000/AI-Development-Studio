# AI Development Studio V1 API contract

Base URL: `http://127.0.0.1:8765`. JSON is UTF-8. The service is local and paper/development-only.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service liveness |
| GET | `/capabilities` | Provider, safety, and execution capabilities |
| GET/POST | `/assignments` | List or enqueue argv-only assignments |
| GET | `/assignments/{id}` | Assignment state, result, and error |
| POST | `/assignments/{id}/cancel` | Request cancellation |
| GET/POST | `/missions` | List/create deadline-bound missions |
| GET | `/missions/{id}` | Mission state and deadline |
| POST | `/missions/{id}/decompose` | Validate and enqueue dependent assignments |
| GET | `/intelligence?project=p&category=c` | Evidence-backed development memory |
| GET/POST | `/projects` | Register or list repositories |
| POST | `/missions/{id}/plan` | Inspect repository and request a validated local-model plan |
| POST | `/missions/{id}/start` | Start deadline and supervised execution |
| POST | `/missions/{id}/pause` or `/resume` | Mission control |
| GET/POST | `/development-requests` | Validate future Trading Studio request documents |

Mission create example:

```json
{"project":"demo","objective":"Add a parser","duration":"1h","retry_budget":2,"resource_limit":1,"completion_requirements":{"tests":true}}
```

Assignment create example:

```json
{"title":"Implement parser","command":["python","-m","unittest","discover"],"validation":[["python","-m","unittest"]],"max_attempts":2}
```

Errors return `{ "error": "..." }` with 400 for invalid input and 404 for unknown IDs. Assignment states are `queued → running → completed|failed|cancelled`; retries return to `queued` until the budget is exhausted. Mission deadlines are absolute UTC timestamps and must be enforced by the worker/controller, not by a model response.
