# Service REST API Documentation
- **Base URL:** `http://localhost:5200` | **Swagger UI:** `http://localhost:5200/docs`
- `GET /api/health` — Health check (`200 OK`)
- `POST /api/scan/start` — Start async extraction (`202 Accepted`)
- `GET /api/scan/{scan_id}/status` — Scan status & checkpoints
- `POST /api/scan/{scan_id}/pause` & `/resume` & `/cancel` — Lifecycle controls
- `GET /api/results/{scan_id}?limit=100&offset=0` — Paginated extracted deals
- `GET /api/scan/list` & `GET /api/scan/statistics` — Jobs and metrics
