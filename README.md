# API Scheduler - Cron for API Calls

Schedule HTTP requests to external targets with automatic execution, retry logic, and comprehensive observability.

## Features

- **Multiple Scheduling Styles**: Interval-based (every N seconds) and Cron expressions
- **Automatic Retry Logic**: Exponential backoff with configurable retries
- **Request Execution**: Send HTTP requests with custom headers, methods, and body templates
- **Comprehensive Tracking**: Detailed logs of runs, attempts, latencies, and error classifications
- **Pause/Resume**: Control schedules without deletion
- **Observability**: Metrics endpoint with aggregated statistics
- **High Concurrency**: Designed to handle many simultaneous schedules
- **Graceful Restarts**: Schedules persisted in PostgreSQL, survives server restarts
- **Production-Ready**: Error handling for slow targets, timeouts, DNS failures, and retries

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Server                            │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ REST API Endpoints                                       │   │
│  │ • POST /api/v1/targets                                   │   │
│  │ • POST /api/v1/schedules                                 │   │
│  │ • POST /api/v1/schedules/{id}/pause|resume              │   │
│  │ • GET  /api/v1/runs?schedule_id=...&status=...           │   │
│  │ • GET  /api/v1/metrics                                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ APScheduler (Async Job Scheduler)                        │   │
│  │ • IntervalTrigger: for "every N seconds"                 │   │
│  │ • CronTrigger: for cron expressions                      │   │
│  │ • WindowTrigger: for time-limited execution              │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ ExecutionEngine (Async HTTP Client)                      │   │
│  │ • aiohttp for non-blocking requests                      │   │
│  │ • Retry logic with exponential backoff                   │   │
│  │ • Timeout handling & DNS error classification            │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              ↓                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ PostgreSQL (SQLAlchemy ORM)                              │   │
│  │ • Targets: URL + method + headers + body template        │   │
│  │ • Schedules: trigger config + status + counters          │   │
│  │ • Runs: execution instance + metadata                    │   │
│  │ • Attempts: individual HTTP request + response + timing  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Data Model

### Targets
Represents an external HTTP endpoint to call.
```json
{
  "id": "uuid",
  "name": "my-webhook",
  "url": "https://example.com/webhook",
  "method": "POST",
  "headers": {"Authorization": "Bearer token"},
  "body_template": "{\"event\": \"scheduled\"}",
  "description": "Send event to external system",
  "created_at": "2026-02-02T10:00:00Z",
  "updated_at": "2026-02-02T10:00:00Z"
}
```

### Schedules
Defines when and how often a target is called.
```json
{
  "id": "uuid",
  "target_id": "uuid",
  "name": "hourly-sync",
  "schedule_type": "interval",
  "interval_seconds": 3600,
  "status": "active",
  "enabled": true,
  "run_count": 142,
  "failure_count": 3,
  "last_run_at": "2026-02-02T10:00:00Z",
  "next_run_at": "2026-02-02T11:00:00Z"
}
```

### Runs
Individual execution of a schedule.
```json
{
  "id": "uuid",
  "schedule_id": "uuid",
  "status": "success",
  "http_status_code": 200,
  "latency_ms": 145.5,
  "response_size_bytes": 256,
  "started_at": "2026-02-02T10:00:00Z",
  "completed_at": "2026-02-02T10:00:00.146Z",
  "attempts": [...]
}
```

### Attempts
Individual HTTP request attempt (may retry).
```json
{
  "id": "uuid",
  "run_id": "uuid",
  "attempt_number": 1,
  "status": "success",
  "request_method": "POST",
  "request_url": "https://example.com/webhook",
  "response_status_code": 200,
  "latency_ms": 145.5,
  "response_size_bytes": 256
}
```

## Setup & Running Locally

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Git

### 1. Clone Repository
```bash
cd ~/Documents/projects/api-schdeuler
```

### 2. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up PostgreSQL
```bash
# Start PostgreSQL (if using Docker)
docker run --name api-scheduler-db \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=api_scheduler \
  -p 5432:5432 \
  -d postgres:15

# Or connect to existing PostgreSQL instance and create database
createdb api_scheduler
```

### 5. Configure Environment
```bash
cp .env.example .env
# Edit .env if needed (defaults work for local PostgreSQL)
```

### 6. Run Application
```bash
# Using uvicorn directly
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or run app/main.py
python app/main.py
```

Server starts at `http://localhost:8000`

### 7. Verify Installation
```bash
# Health check
curl http://localhost:8000/api/v1/health

# API documentation (interactive)
open http://localhost:8000/docs
```

## API Usage Examples

### 1. Create a Target
```bash
curl -X POST http://localhost:8000/api/v1/targets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "webhook-endpoint",
    "url": "https://example.com/webhook",
    "method": "POST",
    "headers": {"Authorization": "Bearer secret"},
    "body_template": "{\"timestamp\": \"now\"}",
    "description": "Call webhook endpoint"
  }'
```

### 2. Create a Schedule (Interval)
```bash
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "target_id": "TARGET_ID",
    "name": "every-5-minutes",
    "schedule_type": "interval",
    "interval_seconds": 300,
    "description": "Execute every 5 minutes"
  }'
```

### 3. Create a Schedule (Cron)
```bash
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "target_id": "TARGET_ID",
    "name": "daily-midnight",
    "schedule_type": "cron",
    "cron_expression": "0 0 * * *",
    "description": "Run daily at midnight UTC"
  }'
```

### 4. Pause Schedule
```bash
curl -X POST http://localhost:8000/api/v1/schedules/{schedule_id}/pause
```

### 5. Resume Schedule
```bash
curl -X POST http://localhost:8000/api/v1/schedules/{schedule_id}/resume
```

### 6. List Runs
```bash
curl "http://localhost:8000/api/v1/runs?schedule_id={schedule_id}&status=success&limit=10"
```

### 7. Get Run Details (with Attempts)
```bash
curl http://localhost:8000/api/v1/runs/{run_id}
```

### 8. Get Metrics
```bash
curl http://localhost:8000/api/v1/metrics
```

## Key Design Decisions

### 1. **Database-Backed Schedules**
- **Why**: Survive server restarts without data loss
- **Trade-off**: Slightly slower startup, but guarantees consistency

### 2. **APScheduler with AsyncIO**
- **Why**: Lightweight, supports multiple trigger types, plays well with FastAPI
- **Alternative Considered**: Celery (heavier, more complex for simple use case)

### 3. **Exponential Backoff Retry Strategy**
- **Why**: Graceful handling of temporary failures (network glitches, temporary overload)
- **Implementation**: 2^(attempt-1) seconds between retries, max 3 attempts

### 4. **aiohttp for HTTP Execution**
- **Why**: Non-blocking, async-friendly, efficient for many concurrent requests
- **Alternative**: `requests` (synchronous, would block scheduler threads)

### 5. **Per-Attempt Error Classification**
- **Why**: Distinguish DNS failures, connection errors, timeouts, 4xx/5xx responses
- **Benefit**: Better observability and debugging

### 6. **Separate Run and Attempt Models**
- **Why**: Single run may have multiple attempts (retries)
- **Flexibility**: Audit trail of what happened at each retry

### 7. **No Distributed Locking**
- **Why**: Single-process scheduler for simplicity; for multi-process, would need Redis lock
- **Assumption**: Deployed as single instance (can scale via multiple services with separate DB if needed)

## Production Considerations & Future Work

### For Production Deployment:

1. **Database**
   - Use managed PostgreSQL (AWS RDS, Google Cloud SQL, etc.)
   - Enable automated backups
   - Monitor query performance, set up indexes on `schedule_id`, `status`

2. **Monitoring & Alerting**
   - Wire metrics endpoint to Prometheus
   - Alert on high failure rates, increasing latencies
   - Track schedule drift (scheduled vs actual execution time)

3. **Distributed Execution**
   - Deploy multiple instances with shared PostgreSQL
   - Implement optimistic locking using version column to prevent duplicate runs
   - Use database-level advisory locks for schedule lock

4. **Security**
   - Add API authentication (OAuth2, API keys)
   - Validate webhook URLs to prevent SSRF attacks
   - Rate limit API endpoints
   - Encrypt sensitive headers/body templates at rest

5. **Resilience**
   - Implement circuit breaker pattern for endpoints that consistently fail
   - Add dead-letter queue for permanently failed schedules
   - Implement schedule timeout enforcement (stop long-running targets)

6. **Observability**
   - Structured logging (JSON format)
   - Distributed tracing integration (Jaeger/DataDog)
   - Real-time dashboard for schedule status
   - Alert on schedule execution drift

7. **Scale**
   - Add task queue (Celery/Bull) if single process becomes bottleneck
   - Implement pagination for large result sets
   - Archive old runs/attempts to separate cold storage

### Next Steps:
1. **Authentication & Authorization**: Add JWT/OAuth2 for secure API access
2. **Webhook Signing**: Support HMAC-SHA256 signatures for webhook verification
3. **Schedule Templates**: Allow dynamic substitution of timestamps, UUIDs in body
4. **Conditional Execution**: "Run if last run succeeded/failed"
5. **Custom Alerting**: Slack/PagerDuty notifications on failures
6. **Dashboard UI**: React frontend for schedule management and run history
7. **Bulk Operations**: Import/export schedules, bulk pause/resume

## Testing

Run tests (assuming test suite exists):
```bash
pytest tests/
```

## Troubleshooting

### Scheduler not picking up new schedules
- Ensure scheduler is running: check `/health` endpoint
- Verify schedule status is `active` and `enabled` is `true`
- Check logs for any exceptions during schedule registration

### Requests timing out
- Increase `REQUEST_TIMEOUT_SECONDS` in `.env`
- Check target endpoint is actually responding
- Verify network connectivity from API Scheduler to target

### Database connection errors
- Verify PostgreSQL is running: `psql -U postgres -d api_scheduler`
- Check `DATABASE_URL` in `.env` is correct
- Ensure firewall rules allow connection to database port

## License

MIT

## Support

For issues or questions, please open a GitHub issue.
