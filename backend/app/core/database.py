import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Using SQLite for easy local development — swap to PostgreSQL for production
# ARCHITECTURAL OPTIMIZATION NOTES:
# 1. Utilize Indexes: Explicit indexes on user_id, scheduled_time in DoseLog
# 2. No SELECT *: Always specify exact columns in queries
# 3. Prefer WHERE Over HAVING: Filter data before grouping
# 4. Avoid Queries Inside Loops: Batch fetch all data
# 5. Use EXISTS() Instead of COUNT(): For existence checks
# 6. Optimize JOINs: Properly indexed foreign keys

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///medtrack_v2.db")

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
