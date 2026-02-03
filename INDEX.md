# API Scheduler - Project Index & Documentation Guide

## 📚 Documentation Files

| File | Purpose | Read First? |
|------|---------|------------|
| **QUICKSTART.md** | 5-minute setup guide | ✅ YES - Start here |
| **README.md** | Complete user guide with architecture | After quickstart |
| **API_REFERENCE.md** | Complete endpoint documentation | When building integrations |
| **IMPLEMENTATION.md** | Architecture, design decisions, production notes | For developers |
| **.env.example** | Environment variables template | Before first run |

## 🚀 Getting Started

### 1. **First Time? Start Here**
```bash
# Read the quickstart (2 min read)
cat QUICKSTART.md

# Then follow the "Quick Start (5 Minutes)" section
```

### 2. **Want Full Details?**
```bash
# Read the complete guide
cat README.md
```

### 3. **Building an Integration?**
```bash
# Reference the API documentation
cat API_REFERENCE.md
```

### 4. **Deploying to Production?**
```bash
# Read architecture & production section
cat IMPLEMENTATION.md
cat README.md | grep -A 50 "Production"
```

## 📁 Source Code Structure

### Core Application (`app/`)

```
app/
├── main.py           - FastAPI application setup, routes registration, lifespan
├── config.py         - Environment configuration (BaseSettings)
├── database.py       - SQLAlchemy engine, session management
├── models.py         - ORM models (Target, Schedule, Run, Attempt)
├── schemas.py        - Pydantic schemas for validation & serialization
├── crud.py           - Database operations (Create, Read, Update, Delete)
├── scheduler.py      - APScheduler integration, ExecutionEngine, job management
├── metrics.py        - Metrics collection and aggregation
└── routes/           - REST API endpoints
    ├── targets.py    - Target CRUD endpoints
    ├── schedules.py  - Schedule CRUD + pause/resume endpoints
    ├── runs.py       - Run listing and inspection endpoints
    └── metrics.py    - Metrics and health check endpoints
```

### Key Modules Explained

#### 1. **models.py** - Database Schema
- `Target` - HTTP endpoint to call
- `Schedule` - When/how to call it (interval, cron, window)
- `Run` - Single execution instance
- `Attempt` - Individual HTTP request (may retry)

#### 2. **crud.py** - Database Layer
- Create/read/update/delete operations
- ~370 lines of database abstraction
- All queries isolated here for easy testing/modification

#### 3. **scheduler.py** - Job Execution Engine
- `ExecutionEngine` class - Async HTTP client with retry logic
- `execute_schedule()` - Async job function for APScheduler
- Error classification (timeout, 4xx, 5xx, DNS, connection)
- Exponential backoff retry logic

#### 4. **schemas.py** - Request/Response Validation
- Pydantic models for type checking
- OpenAPI documentation generation
- Validation and serialization

#### 5. **config.py** - Settings Management
- Reads from environment variables
- Defaults for local development
- Pydantic BaseSettings for validation

#### 6. **routes/** - REST API Endpoints
- Thin controllers that delegate to CRUD layer
- Error handling and HTTP status codes
- Request validation using schemas

## 🔄 Request Flow Example

### Creating and Executing a Schedule

```
1. POST /api/v1/targets
   └─> routes/targets.py:create_target()
       └─> crud.create_target()
           └─> database: INSERT INTO targets

2. POST /api/v1/schedules
   └─> routes/schedules.py:create_schedule()
       └─> crud.create_schedule()
           └─> database: INSERT INTO schedules
       └─> scheduler.py:schedule_job()
           └─> APScheduler.add_job()

3. [APScheduler triggers at scheduled time]
   └─> scheduler.py:execute_schedule()
       └─> ExecutionEngine.execute_request()
           └─> aiohttp: Send HTTP request
       └─> crud.create_run()
           └─> database: INSERT INTO runs
       └─> crud.create_attempt() + update_attempt()
           └─> database: INSERT INTO attempts

4. GET /api/v1/runs/{run_id}
   └─> routes/runs.py:get_run()
       └─> crud.get_run()
           └─> database: SELECT run + attempts
       └─> schemas.RunResponse: Serialize to JSON
           └─> Include all attempts with details
```

## 📊 Database Schema

### Tables

```
targets
├── id (PK)
├── name (UNIQUE)
├── url
├── method
├── headers (JSON)
├── body_template
└── description

schedules
├── id (PK)
├── target_id (FK)
├── name (UNIQUE)
├── schedule_type (ENUM: interval, cron, window)
├── interval_seconds
├── cron_expression
├── status (ENUM: active, paused, stopped)
├── enabled
├── run_count
├── failure_count
└── last_run_at

runs
├── id (PK)
├── schedule_id (FK)
├── status (ENUM: pending, in_progress, success, failed, timeout)
├── http_status_code
├── latency_ms
├── response_size_bytes
├── error_type
├── error_message
└── started_at, completed_at

attempts
├── id (PK)
├── run_id (FK)
├── attempt_number
├── status (ENUM: pending, sent, success, failed, timeout, dns_error, connection_error, retrying)
├── request_method, request_url, request_headers, request_body
├── response_status_code, response_headers, response_body, response_size_bytes
├── latency_ms
├── error_type, error_message
└── sent_at, received_at
```

### Indexes (for queries)
- `schedules(status, enabled)` - Find active schedules
- `runs(schedule_id)` - Get runs for a schedule
- `runs(status)` - Filter by status
- `attempts(run_id)` - Get attempts for a run

## 🛠️ Configuration

### Environment Variables (in `.env`)

```
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/api_scheduler

# Server
HOST=0.0.0.0
PORT=8000
DEBUG=True

# Scheduling
REQUEST_TIMEOUT_SECONDS=30      # HTTP request timeout
REQUEST_MAX_RETRIES=3            # Max retry attempts

# Observability
LOG_LEVEL=INFO
ENABLE_METRICS=True
```

## 🧪 Testing

### Run Tests
```bash
pytest tests/test_api.py -v
```

### Test Coverage
- Target CRUD operations
- Schedule creation and lifecycle
- Pause/resume functionality
- Run listing and filtering
- Metrics endpoint
- Health check

### Integration Tests
- Full request flow: create target → schedule → execute
- Error handling and retry logic
- Concurrent execution handling

## 🐳 Docker Setup

### Compose Services
```yaml
postgres:     # PostgreSQL 15 on port 5432
api:          # FastAPI on port 8000
```

### Quick Commands
```bash
# Start everything
docker-compose up

# Rebuild after code changes
docker-compose up --build

# Stop services
docker-compose down

# View logs
docker-compose logs api      # API logs
docker-compose logs postgres # DB logs
```

## 🚀 Deployment

### Local Development
```bash
./start.sh              # Uses docker-compose
# or
python -m uvicorn app.main:app --reload
```

### Production Deployment
See [IMPLEMENTATION.md](IMPLEMENTATION.md#production-deployment-checklist) for:
- Database migration strategy
- API authentication
- Request validation
- Webhook signing
- Monitoring setup
- High availability config

## 📊 Metrics Exposed

### Endpoint: `GET /api/v1/metrics`

Returns:
- Schedule counts (total, active, paused)
- Run counts (total, success, failed, timeout)
- Attempt counts and success rate
- Latency percentiles (p95, p99, average)
- Response code distribution (4xx, 5xx)
- Uptime since startup

## 🔍 Debugging

### View Logs
```bash
# Container logs
docker-compose logs api -f

# Or stdout if running locally
# Logs include: scheduler actions, HTTP requests, database operations
```

### Database Queries
```bash
# Connect to PostgreSQL
psql postgresql://postgres:postgres@localhost:5432/api_scheduler

# View all schedules
SELECT id, name, schedule_type, status FROM schedules;

# View recent runs
SELECT id, status, http_status_code, latency_ms FROM runs ORDER BY created_at DESC LIMIT 10;

# View run attempts
SELECT run_id, attempt_number, status, response_status_code FROM attempts WHERE run_id = 'RUN_ID';
```

### Database Utilities
```bash
python db_utils.py stats      # Show statistics
python db_utils.py seed       # Load sample data
python db_utils.py reset      # Drop and recreate everything
```

## 🎯 Common Development Tasks

### Add a New Endpoint

1. **Create schema** in `schemas.py` (request/response)
2. **Create route** in `routes/newfeature.py`
3. **Add CRUD** if needed in `crud.py`
4. **Register** route in `main.py`: `app.include_router()`
5. **Write tests** in `tests/test_api.py`

### Modify Database Schema

1. **Update models** in `models.py`
2. **Reset database**: `python db_utils.py reset`
3. **Or manually**: Update `.py` files and re-run migrations

### Change Retry Logic

Edit `scheduler.py`:
- `REQUEST_MAX_RETRIES` config
- `_execute_attempt()` method
- Backoff calculation: `await asyncio.sleep(2 ** (attempt_number - 2))`

### Add Authentication

1. Update `main.py` with FastAPI security
2. Add `Depends(get_current_user)` to routes
3. Update `schemas.py` for auth headers
4. Test with JWT/OAuth2 client

## 📈 Performance Tuning

### Current Limits
- ~100 concurrent requests (configurable)
- Handles 1000s of schedules efficiently
- Single-instance deployment

### Scaling Strategies
- Add database indexes as needed
- Implement connection pooling
- Use Celery for distributed execution
- Add Redis for caching/locking

## 🐛 Known Issues & Limitations

1. **Single-Instance Only** - No built-in distributed locking
   - Solution: Implement advisory locks in PostgreSQL

2. **No API Authentication** - Production needs OAuth2/JWT
   - Solution: Add FastAPI security dependencies

3. **No SSRF Protection** - Requests to private IPs allowed
   - Solution: Validate URLs against IP ranges

4. **Request Body Truncated** - Stored as first 1KB only
   - Solution: Increase response_body column or use external storage

## 💡 Architecture Decisions

### Why FastAPI?
- Modern Python framework
- Built-in OpenAPI/Swagger docs
- Async/await native
- Fast and type-safe

### Why APScheduler?
- Lightweight and flexible
- Multiple trigger types (interval, cron, etc.)
- In-memory job store (persistent via DB)
- Good for simple use cases

### Why PostgreSQL?
- Mature and reliable
- Good for structured data
- ACID guarantees
- JSON support for flexible fields

### Why aiohttp?
- Non-blocking HTTP client
- Efficient for high concurrency
- Built-in session management
- Handles timeouts well

## 📞 Support & Questions

- **API Docs**: Visit `/docs` (interactive Swagger)
- **Health Check**: `GET /api/v1/health`
- **Metrics**: `GET /api/v1/metrics`
- **Logs**: Check docker-compose logs or stdout

## 🎓 Learning Resources

For deeper understanding:
- [FastAPI Documentation](https://fastapi.tiangolo.com)
- [APScheduler Documentation](https://apscheduler.readthedocs.io)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org)
- [PostgreSQL Documentation](https://www.postgresql.org/docs)
- [Pydantic Documentation](https://docs.pydantic.dev)

---

**This index covers all aspects of the API Scheduler project. For quick answers, use Ctrl+F to search this document.**
