# API Scheduler - Quick Start Guide

## What is API Scheduler?

API Scheduler is a "cron for API calls" - a backend service that lets you schedule HTTP requests to external targets. You can:

- 🎯 Define HTTP targets (URL + method + headers + optional body)
- ⏰ Schedule them with intervals or cron expressions
- 👀 Observe execution history with detailed run/attempt tracking
- ⚙️ Pause/resume schedules without deletion
- 📊 Get metrics and insights about execution

## Quick Start (5 Minutes)

### Option 1: With Docker Compose (Easiest)

```bash
# Clone and navigate
cd ~/Documents/projects/api-schdeuler

# Start PostgreSQL and API
docker-compose up

# API is ready at http://localhost:8000
```

### Option 2: Local Setup

```bash
cd ~/Documents/projects/api-schdeuler

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up PostgreSQL (if not running)
# Or skip if you have PostgreSQL running locally

# Initialize database
python db_utils.py create

# Start server
python -m uvicorn app.main:app --reload
```

### Option 3: Using start.sh Script

```bash
cd ~/Documents/projects/api-schdeuler
chmod +x start.sh
./start.sh
```

## Verify Installation

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Should respond: {"status": "healthy"}

# Open API docs
open http://localhost:8000/docs
```

## First Schedule (2 Minutes)

### Step 1: Create a Target (Webhook)

```bash
TARGET_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/targets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-first-webhook",
    "url": "https://webhook.site/unique-uuid",
    "method": "POST",
    "headers": {"Content-Type": "application/json"},
    "body_template": "{\"message\": \"Hello from scheduler\"}",
    "description": "My first scheduled webhook"
  }')

TARGET_ID=$(echo $TARGET_RESPONSE | jq -r '.id')
echo "Created target: $TARGET_ID"
```

### Step 2: Create a Schedule (Every 5 Minutes)

```bash
SCHEDULE_RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d "{
    \"target_id\": \"$TARGET_ID\",
    \"name\": \"every-5-minutes\",
    \"schedule_type\": \"interval\",
    \"interval_seconds\": 300,
    \"description\": \"Execute my webhook every 5 minutes\"
  }")

SCHEDULE_ID=$(echo $SCHEDULE_RESPONSE | jq -r '.id')
echo "Created schedule: $SCHEDULE_ID"
```

### Step 3: Watch It Execute

```bash
# List all runs
curl http://localhost:8000/api/v1/runs

# Get specific run details
RUN_ID="..."  # from the list above
curl http://localhost:8000/api/v1/runs/$RUN_ID

# Get metrics
curl http://localhost:8000/api/v1/metrics
```

## Common Tasks

### Pause a Schedule

```bash
curl -X POST http://localhost:8000/api/v1/schedules/{schedule_id}/pause
```

### Resume a Paused Schedule

```bash
curl -X POST http://localhost:8000/api/v1/schedules/{schedule_id}/resume
```

### List All Schedules

```bash
curl http://localhost:8000/api/v1/schedules
```

### Get Failed Runs

```bash
curl "http://localhost:8000/api/v1/runs?status=failed"
```

### View Attempt Details

```bash
# Get a run with all its attempts
curl http://localhost:8000/api/v1/runs/{run_id}

# Response includes all retry attempts with timestamps and errors
```

## Database Management

```bash
# Show database statistics
python db_utils.py stats

# Seed sample data
python db_utils.py seed

# Reset everything (drop and recreate)
python db_utils.py reset
```

## Schedule Types

### Interval-Based
Run every N seconds:
```json
{
  "schedule_type": "interval",
  "interval_seconds": 300
}
```

### Cron Expression
Run using cron syntax (e.g., every day at 3 AM):
```json
{
  "schedule_type": "cron",
  "cron_expression": "0 3 * * *"
}
```

### Cron Examples
- `0 * * * *` - Every hour
- `*/15 * * * *` - Every 15 minutes
- `0 2 * * 1` - Every Monday at 2 AM
- `0 0 1 * *` - 1st of every month

## API Documentation

Full API reference available in [API_REFERENCE.md](API_REFERENCE.md)

Interactive API docs: http://localhost:8000/docs

## Architecture

```
FastAPI Server (main.py)
    ↓
Routes (targets.py, schedules.py, runs.py, metrics.py)
    ↓
CRUD Layer (crud.py) + Scheduler (scheduler.py)
    ↓
PostgreSQL Database
```

## Key Features

✅ **Automatic Retries** - Exponential backoff for transient failures
✅ **Error Classification** - Distinguish timeouts, DNS errors, 4xx/5xx responses
✅ **Observability** - Track every attempt with timing and error details
✅ **Graceful Restarts** - Schedules persisted, survive server restarts
✅ **Async Execution** - Non-blocking HTTP requests, handle 100+ concurrent schedules
✅ **Metrics** - Get insights into success rates, latencies, and patterns

## Production Checklist

Before deploying to production:

- [ ] Use managed PostgreSQL (AWS RDS, Cloud SQL, etc.)
- [ ] Enable API authentication (JWT/OAuth2)
- [ ] Add HTTPS/TLS
- [ ] Configure request signing for webhooks
- [ ] Set up monitoring and alerting
- [ ] Add database backups
- [ ] Document deployment runbook
- [ ] Load test with actual schedule volume

See [README.md](README.md) for detailed production guidance.

## Troubleshooting

### "Scheduler not executing schedules"
1. Check schedule status: `curl http://localhost:8000/api/v1/schedules/{id}`
2. Verify `status` is `active` and `enabled` is `true`
3. Check server logs for errors

### "PostgreSQL connection refused"
1. Verify PostgreSQL is running: `psql -U postgres`
2. Check `DATABASE_URL` in `.env`
3. If using Docker: ensure postgres container is running

### "Requests timing out"
1. Increase `REQUEST_TIMEOUT_SECONDS` in `.env`
2. Verify target endpoint is actually responding
3. Check network connectivity

### "Too many retries on a schedule"
1. Check target endpoint logs for issues
2. Verify endpoint can handle the request frequency
3. Consider increasing `interval_seconds` or using cron for less frequent execution

## File Structure

```
api-scheduler/
├── app/                      # Application code
│   ├── main.py              # FastAPI app
│   ├── models.py            # Database models
│   ├── schemas.py           # Request/response schemas
│   ├── crud.py              # Database operations
│   ├── scheduler.py         # APScheduler integration
│   ├── metrics.py           # Metrics collection
│   ├── config.py            # Settings
│   ├── database.py          # SQLAlchemy setup
│   └── routes/              # API endpoints
│       ├── targets.py
│       ├── schedules.py
│       ├── runs.py
│       └── metrics.py
├── tests/                    # Test suite
├── docker-compose.yml        # Local development
├── Dockerfile               # Container image
├── requirements.txt         # Python dependencies
├── db_utils.py             # Database utilities
├── README.md               # User documentation
├── IMPLEMENTATION.md       # Architecture details
└── API_REFERENCE.md        # Complete API docs
```

## Next Steps

1. Read [API_REFERENCE.md](API_REFERENCE.md) for complete endpoint documentation
2. Check [IMPLEMENTATION.md](IMPLEMENTATION.md) for architecture details
3. Run `python db_utils.py seed` to load example schedules
4. Explore the interactive docs at `/docs`
5. Try the examples in API_REFERENCE.md

## Support

For issues, questions, or contributions:
1. Check the FAQ in README.md
2. Review logs: `docker-compose logs api` or check stdout
3. Open an issue on GitHub (once repository is created)

---

**Happy scheduling! 🚀**
