from sqlalchemy.orm import Session
from sqlalchemy import func, case, exists, and_
from datetime import datetime, timedelta

from app.models.user import User
from app.models.medication import Medication
from app.models.dose_log import DoseLog


# ──────────────────────────────────────────────
# USER OPERATIONS
# ──────────────────────────────────────────────

def get_or_create_default_user(db: Session) -> User:
    """Get the default user or create one for demo purposes."""
    user = db.query(User.id, User.name, User.email).first()
    if user:
        return db.query(User).filter(User.id == user.id).first()
    new_user = User(name="Demo User", email="demo@medtrack.ai", username="demo", password="password123")
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def create_user(db: Session, username: str, name: str, email: str, password: str, role: str = "patient") -> User:
    """Create a new user with credentials and role."""
    new_user = User(username=username, name=name, email=email, password=password, role=role)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def authenticate_user(db: Session, email: str, password: str):
    """Simple authentication (plain text for this hackathon)."""
    user = db.query(User).filter(User.email == email, User.password == password).first()
    return user


# ──────────────────────────────────────────────
# MEDICATION OPERATIONS (No SELECT *)
# ──────────────────────────────────────────────

def get_medications(db: Session, user_id: int):
    """Rule: No SELECT * — specify exact columns."""
    return db.query(
        Medication.id,
        Medication.name,
        Medication.dosage,
        Medication.time,
        Medication.stock_left
    ).filter(Medication.user_id == user_id).all()


def create_medication(db: Session, user_id: int, name: str, dosage: str, time_str: str, stock_left: int = 0):
    med = Medication(user_id=user_id, name=name, dosage=dosage, time=time_str, stock_left=stock_left)
    db.add(med)
    db.commit()
    db.refresh(med)
    return med


def update_medication(db: Session, med_id: int, user_id: int, name: str, dosage: str, time_str: str, stock_left: int):
    """Update an existing medication's fields."""
    med = db.query(Medication).filter(
        Medication.id == med_id,
        Medication.user_id == user_id
    ).first()
    if not med:
        return None
    med.name = name
    med.dosage = dosage
    med.time = time_str
    med.stock_left = stock_left
    db.commit()
    db.refresh(med)
    return med


def delete_medication(db: Session, med_id: int, user_id: int):
    med = db.query(Medication).filter(
        Medication.id == med_id,
        Medication.user_id == user_id
    ).first()
    if med:
        db.delete(med)
        db.commit()
        return True
    return False


# ──────────────────────────────────────────────
# DOSE LOG OPERATIONS
# ──────────────────────────────────────────────

def check_dose_exists_today(db: Session, user_id: int, medication_id: int) -> bool:
    """Rule: Use EXISTS() instead of COUNT()."""
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    stmt = db.query(
        exists().where(
            and_(
                DoseLog.user_id == user_id,
                DoseLog.medication_id == medication_id,
                DoseLog.scheduled_time >= today_start,
                DoseLog.scheduled_time < today_end,
            )
        )
    )
    return stmt.scalar()


def log_dose(db: Session, user_id: int, medication_id: int, status: str):
    log = DoseLog(
        user_id=user_id,
        medication_id=medication_id,
        scheduled_time=datetime.now(),
        status=status,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_today_logs(db: Session, user_id: int):
    """Get today's dose logs. Rule: No SELECT *, WHERE before grouping."""
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    return db.query(
        DoseLog.id,
        DoseLog.medication_id,
        DoseLog.status,
        DoseLog.scheduled_time
    ).filter(
        DoseLog.user_id == user_id,
        DoseLog.scheduled_time >= today_start,
        DoseLog.scheduled_time < today_end,
    ).all()


# ──────────────────────────────────────────────
# DASHBOARD STATS (Single optimized query)
# ──────────────────────────────────────────────

def get_dashboard_stats(db: Session, user_id: int):
    """Rule: Single aggregated query — no loops, WHERE over HAVING."""
    result = db.query(
        func.count(DoseLog.id).label("total"),
        func.sum(case((DoseLog.status == "taken", 1), else_=0)).label("taken"),
        func.sum(case((DoseLog.status == "missed", 1), else_=0)).label("missed"),
        func.sum(case((DoseLog.status == "ignored", 1), else_=0)).label("ignored"),
    ).filter(DoseLog.user_id == user_id).first()

    total = result.total or 0
    taken = result.taken or 0
    missed = result.missed or 0
    ignored = result.ignored or 0
    pct = round((taken / total) * 100, 1) if total > 0 else 0

    return {
        "total": total,
        "taken": taken,
        "missed": missed,
        "ignored": ignored,
        "adherence_percentage": pct,
    }


def get_weekly_stats(db: Session, user_id: int):
    """Get day-by-day stats for the last 7 days."""
    days = []
    for i in range(6, -1, -1):
        day = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=i)
        next_day = day + timedelta(days=1)

        row = db.query(
            func.count(DoseLog.id).label("total"),
            func.sum(case((DoseLog.status == "taken", 1), else_=0)).label("taken"),
        ).filter(
            DoseLog.user_id == user_id,
            DoseLog.scheduled_time >= day,
            DoseLog.scheduled_time < next_day,
        ).first()

        total = row.total or 0
        taken = row.taken or 0
        days.append({
            "date": day.strftime("%a"),
            "total": total,
            "taken": taken,
            "percentage": round((taken / total) * 100) if total > 0 else 0,
        })
    return days


def get_adherence_rate(db: Session, user_id: int) -> float:
    """Get overall adherence rate for ML features."""
    result = db.query(
        func.count(DoseLog.id).label("total"),
        func.sum(case((DoseLog.status == "taken", 1), else_=0)).label("taken"),
    ).filter(DoseLog.user_id == user_id).first()

    total = result.total or 0
    taken = result.taken or 0
    return (taken / total) if total > 0 else 0.5


# ──────────────────────────────────────────────
# INVENTORY OPERATIONS
# ──────────────────────────────────────────────

def take_medication_and_decrement_stock(db: Session, med_id: int, user_id: int):
    """Mark medication as taken AND decrement stock_left by 1.
    Returns dict with id, name, stock_left or None if not found."""
    med = db.query(
        Medication.id,
        Medication.name,
        Medication.stock_left
    ).filter(
        Medication.id == med_id,
        Medication.user_id == user_id
    ).first()
    
    if not med:
        return None
    
    # Decrement stock (do not go below 0)
    new_stock = max(med.stock_left - 1, 0)
    
    db.query(Medication).filter(
        Medication.id == med_id,
        Medication.user_id == user_id
    ).update({Medication.stock_left: new_stock})
    
    # Need to log that the medication was taken today so fetchTodayDoses sees it
    log = DoseLog(
        user_id=user_id,
        medication_id=med_id,
        scheduled_time=datetime.now(),
        status="taken",
    )
    db.add(log)
    db.commit()
    
    return {
        "id": med.id,
        "name": med.name,
        "stock_left": new_stock
    }


def update_medication_stock(db: Session, med_id: int, user_id: int, new_stock: int):
    """Update stock_left to a new value (refill).
    Returns dict with id, name, stock_left or None if not found."""
    med = db.query(
        Medication.id,
        Medication.name
    ).filter(
        Medication.id == med_id,
        Medication.user_id == user_id
    ).first()
    
    if not med:
        return None
    
    db.query(Medication).filter(
        Medication.id == med_id,
        Medication.user_id == user_id
    ).update({Medication.stock_left: max(new_stock, 0)})
    db.commit()
    
    return {
        "id": med.id,
        "name": med.name,
        "stock_left": max(new_stock, 0)
    }

