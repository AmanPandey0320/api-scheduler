"""
Example test cases for API Scheduler
Run with: pytest tests/test_api.py
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app import crud, schemas, models

# Use in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


class TestTargets:
    """Test target endpoints"""

    def test_create_target(self):
        """Test creating a target"""
        response = client.post(
            "/api/v1/targets",
            json={
                "name": "test-webhook",
                "url": "https://example.com/webhook",
                "method": "POST",
                "headers": {"Authorization": "Bearer token"},
                "body_template": '{"event": "scheduled"}',
                "description": "Test webhook",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "test-webhook"
        assert data["url"] == "https://example.com/webhook"
        assert data["method"] == "POST"

    def test_list_targets(self):
        """Test listing targets"""
        # Create a target first
        client.post(
            "/api/v1/targets",
            json={
                "name": "webhook-1",
                "url": "https://example.com/webhook1",
                "method": "POST",
            },
        )

        response = client.get("/api/v1/targets")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_get_target(self):
        """Test getting a specific target"""
        # Create a target
        create_response = client.post(
            "/api/v1/targets",
            json={
                "name": "webhook-test",
                "url": "https://example.com/test",
                "method": "GET",
            },
        )
        target_id = create_response.json()["id"]

        # Get it
        response = client.get(f"/api/v1/targets/{target_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == target_id
        assert data["name"] == "webhook-test"

    def test_update_target(self):
        """Test updating a target"""
        # Create a target
        create_response = client.post(
            "/api/v1/targets",
            json={
                "name": "webhook-update",
                "url": "https://example.com/old",
                "method": "GET",
            },
        )
        target_id = create_response.json()["id"]

        # Update it
        response = client.put(
            f"/api/v1/targets/{target_id}",
            json={
                "url": "https://example.com/new",
                "method": "POST",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["url"] == "https://example.com/new"
        assert data["method"] == "POST"

    def test_delete_target(self):
        """Test deleting a target"""
        # Create a target
        create_response = client.post(
            "/api/v1/targets",
            json={
                "name": "webhook-delete",
                "url": "https://example.com/delete",
                "method": "GET",
            },
        )
        target_id = create_response.json()["id"]

        # Delete it
        response = client.delete(f"/api/v1/targets/{target_id}")
        assert response.status_code == 204

        # Verify it's deleted
        response = client.get(f"/api/v1/targets/{target_id}")
        assert response.status_code == 404

    def test_duplicate_target_name(self):
        """Test that duplicate target names are rejected"""
        # Create first target
        client.post(
            "/api/v1/targets",
            json={
                "name": "duplicate-test",
                "url": "https://example.com/1",
                "method": "GET",
            },
        )

        # Try to create with same name
        response = client.post(
            "/api/v1/targets",
            json={
                "name": "duplicate-test",
                "url": "https://example.com/2",
                "method": "GET",
            },
        )
        assert response.status_code == 409


class TestSchedules:
    """Test schedule endpoints"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Create a target for use in tests"""
        response = client.post(
            "/api/v1/targets",
            json={
                "name": "test-target",
                "url": "https://example.com/webhook",
                "method": "POST",
            },
        )
        self.target_id = response.json()["id"]

    def test_create_schedule_interval(self):
        """Test creating an interval schedule"""
        response = client.post(
            "/api/v1/schedules",
            json={
                "target_id": self.target_id,
                "name": "every-5-min",
                "schedule_type": "interval",
                "interval_seconds": 300,
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "every-5-min"
        assert data["schedule_type"] == "interval"
        assert data["interval_seconds"] == 300
        assert data["status"] == "active"

    def test_create_schedule_cron(self):
        """Test creating a cron schedule"""
        response = client.post(
            "/api/v1/schedules",
            json={
                "target_id": self.target_id,
                "name": "daily-midnight",
                "schedule_type": "cron",
                "cron_expression": "0 0 * * *",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["schedule_type"] == "cron"
        assert data["cron_expression"] == "0 0 * * *"

    def test_pause_schedule(self):
        """Test pausing a schedule"""
        # Create schedule
        create_response = client.post(
            "/api/v1/schedules",
            json={
                "target_id": self.target_id,
                "name": "pause-test",
                "schedule_type": "interval",
                "interval_seconds": 300,
            },
        )
        schedule_id = create_response.json()["id"]

        # Pause it
        response = client.post(f"/api/v1/schedules/{schedule_id}/pause")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "paused"
        assert data["enabled"] is False

    def test_resume_schedule(self):
        """Test resuming a schedule"""
        # Create and pause schedule
        create_response = client.post(
            "/api/v1/schedules",
            json={
                "target_id": self.target_id,
                "name": "resume-test",
                "schedule_type": "interval",
                "interval_seconds": 300,
            },
        )
        schedule_id = create_response.json()["id"]

        client.post(f"/api/v1/schedules/{schedule_id}/pause")

        # Resume it
        response = client.post(f"/api/v1/schedules/{schedule_id}/resume")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "active"
        assert data["enabled"] is True

    def test_list_schedules(self):
        """Test listing schedules"""
        # Create a schedule
        client.post(
            "/api/v1/schedules",
            json={
                "target_id": self.target_id,
                "name": "list-test",
                "schedule_type": "interval",
                "interval_seconds": 300,
            },
        )

        response = client.get("/api/v1/schedules")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_invalid_schedule_type_interval(self):
        """Test that interval schedule without interval_seconds fails"""
        response = client.post(
            "/api/v1/schedules",
            json={
                "target_id": self.target_id,
                "name": "invalid-interval",
                "schedule_type": "interval",
            },
        )
        assert response.status_code == 400


class TestMetrics:
    """Test metrics endpoint"""

    def test_get_metrics(self):
        """Test getting metrics"""
        response = client.get("/api/v1/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "total_schedules" in data
        assert "total_runs" in data
        assert "successful_runs" in data
        assert "failed_runs" in data

    def test_health_check(self):
        """Test health check endpoint"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
