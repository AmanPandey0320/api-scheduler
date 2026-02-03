# API Scheduler - Implementation Details

## File Structure

```
api-scheduler/
├── app/
│   ├── __init__.py              # Package initialization
│   ├── main.py                  # FastAPI app setup, lifespan, routes
│   ├── config.py                # Settings management (Pydantic)
│   ├── database.py              # SQLAlchemy setup and session management
│   ├── models.py                # SQLAlchemy ORM models (Target, Schedule, Run, Attempt)
│   ├── schemas.py               # Pydantic schemas for request/response validation
│   ├── crud.py                  # Database operations (Create, Read, Update, Delete)
│   ├── scheduler.py             # APScheduler integration and execution engine
│   ├── metrics.py               # Metrics collection and aggregation
│   └── routes/
│       ├── __init__.py
│       ├── targets.py           # Target CRUD endpoints
│       ├── schedules.py         # Schedule CRUD and pause/resume endpoints
│       ├── runs.py              # Run listing and inspection endpoints
│       └── metrics.py           # Metrics and health check endpoints
├── tests/
│   ├── __init__.py
│   └── test_api.py              # Integration tests
├── Dockerfile                   # Container image definition
├── docker-compose.yml           # Local development with PostgreSQL
├── requirements.txt             # Python dependencies
├── pyproject.toml              # Project metadata
├── .env.example                # Environment variables template
├── .gitignore                  # Git ignore rules
├── start.sh                    # Quick start script
├── README.md                   # User documentation
└── IMPLEMENTATION.md           # This file
```

## Component Overview

### 1. **Models (SQLAlchemy ORM)**

#### Target
- Represents an external HTTP endpoint
- Stores URL, method, headers, body template
- Can have multiple schedules

#### Schedule
- Defines when/how often a target is called
- Supports INTERVAL, WINDOW, and CRON trigger types
- Tracks run count, failure count, last/next run times
- Can be paused/resumed

#### Run
- Individual execution of a schedule
- Tracks overall status, latency, response size, errors
- Has one or more Attempts (for retries)

#### Attempt
- Individual HTTP request attempt
- Stores request details (method, URL, headers, body)
- Stores response details (status code, headers, body)
- Tracks timing and error classification

### 2. **CRUD Operations (crud.py)**

Provides database layer abstraction:
- Target: create, get, list, update, delete
- Schedule: create, get, list, update, pause, resume, delete
- Run: create, get, list, update_status
- Attempt: create, update

### 3. **Scheduler (scheduler.py)**

**ExecutionEngine Class:**
- Async HTTP client using aiohttp
- Retry logic with exponential backoff
- Error classification (timeout, connection, 4xx, 5xx, etc.)
- Tracks both Run and Attempt records

**Scheduler Integration:**
- `execute_schedule()`: Async job that executes when schedule triggers
- `schedule_job()`: Adds schedule to APScheduler with appropriate trigger
- `initialize_scheduler()`: Loads all active schedules from database on startup
- `get_scheduler()`: Returns global scheduler singleton

### 4. **API Routes**

#### /api/v1/targets
- `POST /targets` - Create target
- `GET /targets` - List targets
- `GET /targets/{id}` - Get target details
- `PUT /targets/{id}` - Update target
- `DELETE /targets/{id}` - Delete target

#### /api/v1/schedules
- `POST /schedules` - Create schedule
- `GET /schedules` - List schedules
- `GET /schedules/{id}` - Get schedule
- `PUT /schedules/{id}` - Update schedule
- `POST /schedules/{id}/pause` - Pause schedule
- `POST /schedules/{id}/resume` - Resume schedule
- `DELETE /schedules/{id}` - Delete schedule

#### /api/v1/runs
- `GET /runs` - List runs (with filtering)
- `GET /runs/{id}` - Get run with all attempts

#### /api/v1/metrics
- `GET /metrics` - Get aggregated metrics
- `GET /health` - Health check

## Error Handling & Resilience

### Request Execution Strategy

1. **Attempt Execution**
   - Send HTTP request with configured timeout
   - Capture response status, headers, body
   - Calculate latency and response size

2. **Error Classification**
   ```
   Success (2xx)          → Run succeeds immediately
   4xx (Client Error)     → Run fails, no retry
   5xx (Server Error)     → Mark as RETRYING, exponential backoff
   Timeout                → Mark as TIMEOUT, retry with backoff
   Connection Error       → Mark as CONNECTION_ERROR, retry
   DNS Error              → Mark as DNS_ERROR, retry
   ```

3. **Retry Logic**
   - Max retries: 3 attempts (configurable)
   - Backoff: 2^(attempt-1) seconds (1s, 2s, 4s)
   - Only retries on transient errors (5xx, timeout, connection)
   - 4xx errors treated as permanent failures

### Graceful Degradation

- **Slow Targets**: Requests timeout after `REQUEST_TIMEOUT_SECONDS`
- **Unresponsive Targets**: Marked as failed after max retries
- **High Load**: Requests queued in asyncio event loop
- **Target Unavailable**: Gracefully handled, logged for visibility

## Concurrency & Scalability

### Current Implementation
- **Single-Process Scheduler**: One APScheduler instance per API instance
- **Async Job Execution**: Non-blocking HTTP requests using aiohttp
- **Database-Backed State**: All schedules persisted in PostgreSQL
- **No Distributed Locking**: Assumes single instance deployment

### Scalability Considerations

**For Single Instance:**
- Handle up to ~100 concurrent requests (configurable)
- Limited by PostgreSQL connection pool and network I/O
- Suitable for 1000s of schedules with proper database indexes

**For Multi-Instance (Future):**
- Add advisory locks in PostgreSQL for distributed locking
- Implement version field in Schedule for optimistic locking
- Use Celery/Bull for distributed task queue
- Ensure idempotent operations (no duplicate executions)

## Database Schema

### Indexes (Performance)
```sql
CREATE INDEX idx_schedule_status ON schedules(status, enabled);
CREATE INDEX idx_run_schedule_id ON runs(schedule_id);
CREATE INDEX idx_run_status ON runs(status);
CREATE INDEX idx_run_created_at ON runs(created_at);
CREATE INDEX idx_attempt_run_id ON attempts(run_id);
CREATE INDEX idx_attempt_status ON attempts(status);
```

### Query Patterns

**Common Queries:**
- Get active schedules for initialization: `WHERE status='active' AND enabled=true`
- List runs for a schedule: `WHERE schedule_id=? ORDER BY created_at DESC`
- Get run with all attempts: `JOIN attempts WHERE run_id=?`
- Metrics aggregation: `COUNT/AVG across Runs and Attempts`

## Configuration

### Environment Variables
```
DATABASE_URL=postgresql://...              # PostgreSQL connection
HOST=0.0.0.0                              # API listen address
PORT=8000                                 # API port
DEBUG=True                                # Debug logging
REQUEST_TIMEOUT_SECONDS=30               # HTTP timeout
REQUEST_MAX_RETRIES=3                    # Max retry attempts
APSCHEDULER_TIMEZONE=UTC                 # Scheduler timezone
MAX_CONCURRENT_REQUESTS=100              # Concurrent request limit
LOG_LEVEL=INFO                           # Logging level
ENABLE_METRICS=True                      # Metrics collection
```

## Testing Strategy

### Unit Tests
- Database operations (CRUD)
- Error classification logic
- Metrics calculation

### Integration Tests
- API endpoint functionality
- Schedule creation and execution
- Pause/resume operations
- Run tracking and attempt recording

### Load Testing
- Simulate 100+ concurrent schedules
- Measure execution latency and throughput
- Verify no duplicate executions

## Monitoring & Observability

### Metrics Endpoint
```json
GET /api/v1/metrics
{
  "total_schedules": 100,
  "active_schedules": 95,
  "paused_schedules": 5,
  "total_runs": 5000,
  "successful_runs": 4900,
  "failed_runs": 50,
  "timeout_runs": 50,
  "average_latency_ms": 245.5,
  "p95_latency_ms": 450.0,
  "p99_latency_ms": 750.0,
  "total_4xx_responses": 10,
  "total_5xx_responses": 40,
  "uptime_since": "2026-02-02T10:00:00Z"
}
```

### Logging
- All events logged with structured context
- Separate logs for: scheduler, executor, API, database
- Error stack traces for debugging

### Future Enhancements
- Prometheus metrics export
- Distributed tracing (Jaeger integration)
- Alert notifications (Slack, PagerDuty)
- Dashboard UI for monitoring

## Production Deployment Checklist

- [ ] Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- [ ] Enable SSL/TLS for API endpoints
- [ ] Add API authentication (JWT, OAuth2)
- [ ] Configure request signing for webhooks (HMAC-SHA256)
- [ ] Set up database backups and replication
- [ ] Enable query logging and slow query monitoring
- [ ] Configure CloudWatch/Datadog metrics export
- [ ] Set up alerting for failures and latency
- [ ] Implement request validation (URL validation, SSRF protection)
- [ ] Rate limit API endpoints
- [ ] Document deployment runbook
- [ ] Set up canary/blue-green deployment strategy
