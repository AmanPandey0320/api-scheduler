#!/usr/bin/env python3
"""
Database utility script for API Scheduler
Usage: python db_utils.py <command>
"""

import sys
import argparse
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base
from app import models

# Create engine
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


def create_tables():
    """Create all database tables"""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables created successfully")


def drop_tables():
    """Drop all database tables (WARNING: destructive)"""
    confirm = input("⚠️  This will delete all data. Type 'yes' to confirm: ")
    if confirm.lower() == "yes":
        print("Dropping database tables...")
        Base.metadata.drop_all(bind=engine)
        print("✅ Tables dropped")
    else:
        print("Cancelled")


def seed_sample_data():
    """Add sample data for testing"""
    print("Seeding sample data...")
    db = SessionLocal()
    
    try:
        # Check if data already exists
        existing = db.query(models.Target).count()
        if existing > 0:
            print("Sample data already exists, skipping...")
            return
        
        # Create sample targets
        target1 = models.Target(
            id="sample-1",
            name="jsonplaceholder-posts",
            url="https://jsonplaceholder.typicode.com/posts/1",
            method="GET",
            headers={},
            description="Public API for testing",
        )
        target2 = models.Target(
            id="sample-2",
            name="webhook-example",
            url="https://webhook.site/unique-id",
            method="POST",
            headers={"Content-Type": "application/json"},
            body_template='{"event": "scheduled", "timestamp": "now"}',
            description="Example webhook endpoint",
        )
        
        db.add(target1)
        db.add(target2)
        db.commit()
        
        # Create sample schedules
        schedule1 = models.Schedule(
            id="sample-sched-1",
            target_id="sample-1",
            name="fetch-posts-every-30min",
            schedule_type=models.ScheduleType.INTERVAL,
            interval_seconds=1800,
            status=models.ScheduleStatus.ACTIVE,
            enabled=True,
            description="Fetch posts from JSONPlaceholder every 30 minutes",
        )
        schedule2 = models.Schedule(
            id="sample-sched-2",
            target_id="sample-2",
            name="webhook-daily-3am",
            schedule_type=models.ScheduleType.CRON,
            cron_expression="0 3 * * *",
            status=models.ScheduleStatus.PAUSED,
            enabled=False,
            description="Send webhook notification daily at 3 AM UTC",
        )
        
        db.add(schedule1)
        db.add(schedule2)
        db.commit()
        
        print("✅ Sample data created:")
        print("  - Targets: 2")
        print("  - Schedules: 2")
        print("\n📝 Sample Target IDs:")
        print("  - sample-1: jsonplaceholder-posts")
        print("  - sample-2: webhook-example")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
    finally:
        db.close()


def show_stats():
    """Display database statistics"""
    db = SessionLocal()
    
    try:
        targets = db.query(models.Target).count()
        schedules = db.query(models.Schedule).count()
        runs = db.query(models.Run).count()
        attempts = db.query(models.Attempt).count()
        
        print("\n📊 Database Statistics")
        print("=" * 40)
        print(f"Targets:    {targets}")
        print(f"Schedules:  {schedules}")
        print(f"Runs:       {runs}")
        print(f"Attempts:   {attempts}")
        
        # Status breakdown
        active = db.query(models.Schedule).filter(
            models.Schedule.status == models.ScheduleStatus.ACTIVE
        ).count()
        paused = db.query(models.Schedule).filter(
            models.Schedule.status == models.ScheduleStatus.PAUSED
        ).count()
        
        if schedules > 0:
            print(f"\nSchedule Status:")
            print(f"  Active:    {active}")
            print(f"  Paused:    {paused}")
        
        # Run status breakdown
        if runs > 0:
            success = db.query(models.Run).filter(
                models.Run.status == models.RunStatus.SUCCESS
            ).count()
            failed = db.query(models.Run).filter(
                models.Run.status == models.RunStatus.FAILED
            ).count()
            
            print(f"\nRun Status:")
            print(f"  Success:   {success}")
            print(f"  Failed:    {failed}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        db.close()


def reset():
    """Reset database (drop and recreate)"""
    drop_tables()
    create_tables()
    seed_sample_data()


def main():
    parser = argparse.ArgumentParser(description="API Scheduler Database Utilities")
    parser.add_argument(
        "command",
        choices=["create", "drop", "seed", "stats", "reset"],
        help="Command to run",
    )
    
    args = parser.parse_args()
    
    if args.command == "create":
        create_tables()
    elif args.command == "drop":
        drop_tables()
    elif args.command == "seed":
        seed_sample_data()
    elif args.command == "stats":
        show_stats()
    elif args.command == "reset":
        reset()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python db_utils.py <command>")
        print("Commands:")
        print("  create  - Create all database tables")
        print("  drop    - Drop all database tables")
        print("  seed    - Add sample data")
        print("  stats   - Show database statistics")
        print("  reset   - Drop, recreate, and seed database")
        sys.exit(1)
    
    main()
