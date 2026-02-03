# API Scheduler - Complete API Reference

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication
Currently, no authentication is required. For production, add JWT/OAuth2 using FastAPI security dependencies.

---

## Targets Endpoints

### 1. Create Target
Create a new HTTP target to be scheduled.

**Endpoint:** `POST /targets`

**Request:**
```json
{
  "name": "my-webhook",
  "url": "https://example.com/webhook",
  "method": "POST",
  "headers": {
    "Authorization": "Bearer token123",
    "X-Custom-Header": "value"
  },
  "body_template": "{\"event\": \"scheduled\", \"timestamp\": \"now\"}",
  "description": "Send webhook notification"
}
```

**Response:** `201 Created`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "my-webhook",
  "url": "https://example.com/webhook",
  "method": "POST",
  "headers": {
    "Authorization": "Bearer token123",
    "X-Custom-Header": "value"
  },
  "body_template": "{\"event\": \"scheduled\", \"timestamp\": \"now\"}",
  "description": "Send webhook notification",
  "created_at": "2026-02-02T10:00:00Z",
  "updated_at": "2026-02-02T10:00:00Z"
}
```

**Errors:**
- `409 Conflict` - Target with this name already exists
- `500 Internal Server Error` - Database error

---

### 2. List Targets
Retrieve all configured targets with pagination.

**Endpoint:** `GET /targets?skip=0&limit=100`

**Query Parameters:**
- `skip` (int, default=0) - Number of records to skip
- `limit` (int, default=100, max=100) - Number of records to return

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "my-webhook",
      "url": "https://example.com/webhook",
      "method": "POST",
      "headers": {...},
      "body_template": "...",
      "description": "Send webhook notification",
      "created_at": "2026-02-02T10:00:00Z",
      "updated_at": "2026-02-02T10:00:00Z"
    }
  ],
  "total": 1
}
```

---

### 3. Get Target
Retrieve a specific target by ID.

**Endpoint:** `GET /targets/{target_id}`

**Response:** `200 OK` (same as Create response)

**Errors:**
- `404 Not Found` - Target not found

---

### 4. Update Target
Update target configuration (name, URL, headers, body template, description).

**Endpoint:** `PUT /targets/{target_id}`

**Request:** (all fields optional)
```json
{
  "name": "updated-webhook",
  "url": "https://new-example.com/webhook",
  "method": "POST",
  "headers": {"Authorization": "Bearer newtoken"},
  "body_template": "new body",
  "description": "Updated description"
}
```

**Response:** `200 OK` (updated target object)

**Errors:**
- `404 Not Found` - Target not found
- `409 Conflict` - New name conflicts with existing target

---

### 5. Delete Target
Delete a target and all associated schedules and runs.

**Endpoint:** `DELETE /targets/{target_id}`

**Response:** `204 No Content`

**Errors:**
- `404 Not Found` - Target not found

---

## Schedules Endpoints

### 1. Create Schedule
Create a new schedule for a target.

**Endpoint:** `POST /schedules`

**Request (Interval):**
```json
{
  "target_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "every-5-minutes",
  "schedule_type": "interval",
  "interval_seconds": 300,
  "description": "Execute target every 5 minutes"
}
```

**Request (Cron):**
```json
{
  "target_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "daily-midnight",
  "schedule_type": "cron",
  "cron_expression": "0 0 * * *",
  "description": "Execute daily at midnight UTC"
}
```

**Request (Window):**
```json
{
  "target_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "10-minute-window",
  "schedule_type": "window",
  "window_duration_seconds": 600,
  "description": "Execute for 10 minutes then stop"
}
```

**Response:** `201 Created`
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "target_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "every-5-minutes",
  "schedule_type": "interval",
  "interval_seconds": 300,
  "window_duration_seconds": null,
  "cron_expression": null,
  "status": "active",
  "enabled": true,
  "description": "Execute target every 5 minutes",
  "last_run_at": null,
  "next_run_at": "2026-02-02T10:05:00Z",
  "run_count": 0,
  "failure_count": 0,
  "created_at": "2026-02-02T10:00:00Z",
  "updated_at": "2026-02-02T10:00:00Z"
}
```

**Errors:**
- `400 Bad Request` - Missing required fields or invalid schedule type
- `404 Not Found` - Target not found
- `409 Conflict` - Schedule name already exists

---

### 2. List Schedules
Retrieve all schedules with optional filtering.

**Endpoint:** `GET /schedules?target_id=...&status=active&skip=0&limit=100`

**Query Parameters:**
- `target_id` (string, optional) - Filter by target ID
- `status` (string, optional) - Filter by status (active/paused/stopped)
- `skip` (int, default=0) - Number of records to skip
- `limit` (int, default=100, max=1000) - Number of records to return

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "target_id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "every-5-minutes",
      "schedule_type": "interval",
      "interval_seconds": 300,
      "status": "active",
      "enabled": true,
      "run_count": 42,
      "failure_count": 2,
      "last_run_at": "2026-02-02T10:04:50Z",
      "next_run_at": "2026-02-02T10:05:00Z",
      ...
    }
  ],
  "total": 1
}
```

---

### 3. Get Schedule
Retrieve a specific schedule by ID.

**Endpoint:** `GET /schedules/{schedule_id}`

**Response:** `200 OK` (same as Create response)

**Errors:**
- `404 Not Found` - Schedule not found

---

### 4. Update Schedule
Update schedule metadata (name, description). Note: To change schedule type/timing, delete and recreate.

**Endpoint:** `PUT /schedules/{schedule_id}`

**Request:**
```json
{
  "name": "updated-name",
  "description": "Updated description"
}
```

**Response:** `200 OK` (updated schedule object)

**Errors:**
- `404 Not Found` - Schedule not found
- `409 Conflict` - New name conflicts

---

### 5. Pause Schedule
Stop execution without deleting the schedule (useful for maintenance).

**Endpoint:** `POST /schedules/{schedule_id}/pause`

**Response:** `200 OK`
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "paused",
  "enabled": false,
  ...
}
```

**Errors:**
- `404 Not Found` - Schedule not found

---

### 6. Resume Schedule
Resume a paused schedule.

**Endpoint:** `POST /schedules/{schedule_id}/resume`

**Response:** `200 OK`
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "active",
  "enabled": true,
  ...
}
```

**Errors:**
- `404 Not Found` - Schedule not found

---

### 7. Delete Schedule
Delete a schedule and all associated runs.

**Endpoint:** `DELETE /schedules/{schedule_id}`

**Response:** `204 No Content`

**Errors:**
- `404 Not Found` - Schedule not found

---

## Runs Endpoints

### 1. List Runs
Retrieve execution history with detailed filtering.

**Endpoint:** `GET /runs?schedule_id=...&status=success&start_time=...&end_time=...&limit=100&offset=0`

**Query Parameters:**
- `schedule_id` (string, optional) - Filter by schedule ID
- `status` (string, optional) - Filter by status (pending/in_progress/success/failed/timeout)
- `start_time` (datetime, optional) - Filter runs created after this time (ISO 8601)
- `end_time` (datetime, optional) - Filter runs created before this time (ISO 8601)
- `limit` (int, default=100, max=1000) - Number of records to return
- `offset` (int, default=0) - Number of records to skip

**Response:** `200 OK`
```json
{
  "total": 42,
  "limit": 100,
  "offset": 0,
  "items": [
    {
      "id": "770e8400-e29b-41d4-a716-446655440002",
      "schedule_id": "660e8400-e29b-41d4-a716-446655440001",
      "status": "success",
      "http_status_code": 200,
      "latency_ms": 145.5,
      "response_size_bytes": 256,
      "error_type": null,
      "error_message": null,
      "started_at": "2026-02-02T10:04:50Z",
      "completed_at": "2026-02-02T10:04:50.146Z",
      "created_at": "2026-02-02T10:04:50Z",
      "attempts": [...]
    }
  ]
}
```

---

### 2. Get Run Details
Retrieve a specific run with all attempt history.

**Endpoint:** `GET /runs/{run_id}`

**Response:** `200 OK`
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "schedule_id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "success",
  "http_status_code": 200,
  "latency_ms": 145.5,
  "response_size_bytes": 256,
  "error_type": null,
  "error_message": null,
  "started_at": "2026-02-02T10:04:50Z",
  "completed_at": "2026-02-02T10:04:50.146Z",
  "created_at": "2026-02-02T10:04:50Z",
  "attempts": [
    {
      "id": "880e8400-e29b-41d4-a716-446655440003",
      "attempt_number": 1,
      "status": "success",
      "request_method": "POST",
      "request_url": "https://example.com/webhook",
      "request_headers": {
        "Authorization": "Bearer token123"
      },
      "request_body": "{\"event\": \"scheduled\"}",
      "response_status_code": 200,
      "response_size_bytes": 256,
      "latency_ms": 145.5,
      "error_type": null,
      "error_message": null,
      "sent_at": "2026-02-02T10:04:50Z",
      "received_at": "2026-02-02T10:04:50.146Z",
      "created_at": "2026-02-02T10:04:50Z"
    }
  ]
}
```

**Errors:**
- `404 Not Found` - Run not found

---

## Metrics Endpoint

### Get System Metrics
Retrieve aggregated statistics about all schedules, runs, and attempts.

**Endpoint:** `GET /metrics`

**Response:** `200 OK`
```json
{
  "total_schedules": 5,
  "active_schedules": 3,
  "paused_schedules": 2,
  "total_runs": 127,
  "successful_runs": 120,
  "failed_runs": 5,
  "timeout_runs": 2,
  "total_attempts": 135,
  "successful_attempts": 120,
  "failed_attempts": 15,
  "average_latency_ms": 245.5,
  "p95_latency_ms": 450.0,
  "p99_latency_ms": 750.0,
  "total_4xx_responses": 3,
  "total_5xx_responses": 12,
  "uptime_since": "2026-02-02T09:00:00Z"
}
```

---

## Health Check Endpoint

### Health Status
Simple health check to verify API and database connectivity.

**Endpoint:** `GET /health`

**Response:** `200 OK`
```json
{
  "status": "healthy"
}
```

**Errors:**
- `503 Service Unavailable` - Database connection failed

---

## Status Codes Reference

| Code | Meaning |
|------|---------|
| 200 | OK - Request successful |
| 201 | Created - Resource created successfully |
| 204 | No Content - Request successful, no response body |
| 400 | Bad Request - Invalid request parameters |
| 404 | Not Found - Resource not found |
| 409 | Conflict - Resource already exists or name conflict |
| 500 | Internal Server Error - Server error occurred |
| 503 | Service Unavailable - Database unavailable |

---

## Cron Expression Examples

The scheduler supports standard cron expressions:

```
# Every minute
* * * * *

# Every 5 minutes
*/5 * * * *

# Every hour at :00
0 * * * *

# Daily at midnight UTC
0 0 * * *

# Daily at 3:30 AM UTC
30 3 * * *

# Monday to Friday at 9 AM UTC
0 9 * * 1-5

# 1st of every month at midnight
0 0 1 * *

# Every Sunday at noon UTC
0 12 * * 0
```

---

## Rate Limiting

Currently no rate limiting is implemented. For production, consider:
- API key-based rate limiting (100 requests/minute per key)
- IP-based rate limiting (1000 requests/minute per IP)
- Per-user quota system

---

## Common Use Cases

### Example 1: Daily Health Check
```bash
# Create target
TARGET=$(curl -s -X POST http://localhost:8000/api/v1/targets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "health-check",
    "url": "https://api.example.com/health",
    "method": "GET"
  }' | jq -r '.id')

# Create daily schedule
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d "{
    \"target_id\": \"$TARGET\",
    \"name\": \"daily-health-check\",
    \"schedule_type\": \"cron\",
    \"cron_expression\": \"0 * * * *\"
  }"
```

### Example 2: Webhook Every 30 Minutes
```bash
# Create target with POST body
TARGET=$(curl -s -X POST http://localhost:8000/api/v1/targets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "webhook",
    "url": "https://webhook.site/unique-id",
    "method": "POST",
    "headers": {"Content-Type": "application/json"},
    "body_template": "{\"timestamp\": \"now\", \"event\": \"sync\"}"
  }' | jq -r '.id')

# Schedule every 30 minutes
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d "{
    \"target_id\": \"$TARGET\",
    \"name\": \"webhook-every-30min\",
    \"schedule_type\": \"interval\",
    \"interval_seconds\": 1800
  }"
```

### Example 3: Monitor Failed Runs
```bash
# Get failed runs in last hour
curl "http://localhost:8000/api/v1/runs?status=failed&start_time=2026-02-02T09:00:00Z"

# Get specific run with all attempt details
RUN_ID="770e8400-e29b-41d4-a716-446655440002"
curl http://localhost:8000/api/v1/runs/$RUN_ID
```
