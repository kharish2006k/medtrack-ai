"""
API Routes for MedTrack AI
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
import csv
import io

from app.core.database import get_db
from app.crud import (
    get_or_create_default_user,
    get_user_by_email,
    create_user,
    authenticate_user,
    get_medications,
    create_medication,
    update_medication,
    delete_medication,
    log_dose,
    get_today_logs,
    get_dashboard_stats,
    get_weekly_stats,
    get_adherence_rate,
    take_medication_and_decrement_stock,
    update_medication_stock,
)
from app.ml.predictor import predict_miss_probability
from app.chatbot import process_chat

router = APIRouter(prefix="/api")


# ── Pydantic Schemas ──────────────────────────────────────

class MedicationCreate(BaseModel):
    name: str
    dosage: str
    time: str  # "HH:MM"
    stock_left: int = 0  # Initial stock count


class MedicationUpdate(BaseModel):
    name: str
    dosage: str
    time: str
    stock_left: int = 0


class RefillRequest(BaseModel):
    new_stock: int  # New stock amount


class UserRegister(BaseModel):
    username: str
    name: str
    email: str
    password: str
    role: str = "patient"


class LoginRequest(BaseModel):
    email: str
    password: str


class LinkPatientRequest(BaseModel):
    patient_username: str  # Patient email or username to link


class DoseLogCreate(BaseModel):
    medication_id: int
    status: str  # 'taken', 'missed', 'ignored'


class ChatMessage(BaseModel):
    message: str


# ── Auth Routes ──────────────────────────────────────────

@router.post("/register")
def register_user(payload: UserRegister, db: Session = Depends(get_db)):
    existing = get_user_by_email(db, payload.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = create_user(db, payload.username, payload.name, payload.email, payload.password, payload.role)
    return {"id": user.id, "username": user.username, "name": user.name, "email": user.email, "role": user.role}


@router.post("/login")
def login_user(payload: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"id": user.id, "username": user.username, "name": user.name, "email": user.email, "role": user.role}


@router.get("/user/{user_id}")
def get_user_profile(user_id: int, db: Session = Depends(get_db)):
    from app.models.user import User
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user.id, "username": user.username, "name": user.name, "email": user.email, "role": user.role}


# ── Medication & Logs ────────────────────────────────────

@router.get("/medications/monitor/{user_id}")
def monitor_patient_medications(user_id: int, db: Session = Depends(get_db)):
    """Caretaker endpoint to view linked patient's medications.
    This is role-aware: only select required columns, no SELECT *."""
    from app.models.user import User
    
    # Get caretaker (demo: assume user_id 1 is calling)
    caretaker = db.query(User.id, User.role, User.linked_patient_id).filter(User.id == 1).first()
    
    if not caretaker:
        raise HTTPException(status_code=404, detail="Caretaker not found")
    
    if caretaker.role != "caretaker":
        raise HTTPException(status_code=400, detail="Only caretakers can monitor patients")
    
    # Get patient's medications (only if linked)
    if caretaker.linked_patient_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to view this patient's data")
    
    meds = get_medications(db, user_id)
    return [
        {"id": m.id, "name": m.name, "dosage": m.dosage, "time": m.time, "stock_left": m.stock_left, "is_taken": False}
        for m in meds
    ]


@router.get("/medications")
def list_medications(db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    meds = get_medications(db, user.id)
    return [
        {"id": m.id, "name": m.name, "dosage": m.dosage, "time": m.time, "stock_left": m.stock_left}
        for m in meds
    ]


@router.post("/medications")
def add_medication(payload: MedicationCreate, db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    med = create_medication(db, user.id, payload.name, payload.dosage, payload.time, payload.stock_left)
    return {"id": med.id, "name": med.name, "dosage": med.dosage, "time": med.time, "stock_left": med.stock_left}


@router.put("/medications/{med_id}")
def edit_medication(med_id: int, payload: MedicationUpdate, db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    med = update_medication(db, med_id, user.id, payload.name, payload.dosage, payload.time, payload.stock_left)
    if not med:
        raise HTTPException(status_code=404, detail="Medication not found")
    return {"id": med.id, "name": med.name, "dosage": med.dosage, "time": med.time, "stock_left": med.stock_left}


@router.delete("/medications/{med_id}")
def remove_medication(med_id: int, db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    success = delete_medication(db, med_id, user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Medication not found")
    return {"status": "deleted"}


@router.post("/medications/{med_id}/take")
def take_medication(med_id: int, db: Session = Depends(get_db)):
    """Mark medication as taken and decrement stock by 1.
    Returns the updated stock_left count."""
    user = get_or_create_default_user(db)
    result = take_medication_and_decrement_stock(db, med_id, user.id)
    if not result:
        raise HTTPException(status_code=404, detail="Medication not found")
    return {"id": result["id"], "name": result["name"], "stock_left": result["stock_left"]}


@router.put("/medications/{med_id}/refill")
def refill_medication(med_id: int, payload: RefillRequest, db: Session = Depends(get_db)):
    """Update stock_left to a new value (refill)."""
    user = get_or_create_default_user(db)
    result = update_medication_stock(db, med_id, user.id, payload.new_stock)
    if not result:
        raise HTTPException(status_code=404, detail="Medication not found")
    return {"id": result["id"], "name": result["name"], "stock_left": result["stock_left"]}


# ── Dose Log Endpoints ────────────────────────────────────

@router.post("/doses")
def record_dose(payload: DoseLogCreate, db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    if payload.status not in ("taken", "missed", "ignored"):
        raise HTTPException(status_code=400, detail="Status must be taken, missed, or ignored")
    log = log_dose(db, user.id, payload.medication_id, payload.status)
    return {"id": log.id, "status": log.status, "time": str(log.scheduled_time)}


@router.get("/doses/today")
def today_doses(db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    logs = get_today_logs(db, user.id)
    return [
        {"id": log_entry.id, "medication_id": log_entry.medication_id, "status": log_entry.status, "time": str(log_entry.scheduled_time)}
        for log_entry in logs
    ]


@router.post("/doses/simulate-missed")
def simulate_missed_dose(payload: DoseLogCreate, db: Session = Depends(get_db)):
    """Demo Endpoint: Simulate a missed dose for caretaker notification testing.
    Logs a 'missed' dose without decrementing stock."""
    user = get_or_create_default_user(db)
    log = log_dose(db, user.id, payload.medication_id, "missed")
    return {
        "id": log.id,
        "status": "missed",
        "medication_id": payload.medication_id,
        "time": str(log.scheduled_time),
        "alert": "⚠️ Alert triggered: Patient missed a dose!",
    }


# ── Dashboard Stats ───────────────────────────────────────

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    stats = get_dashboard_stats(db, user.id)
    weekly = get_weekly_stats(db, user.id)

    # ML prediction for the current moment
    now = datetime.now()
    adherence = get_adherence_rate(db, user.id)
    prediction = predict_miss_probability(now.hour, now.weekday(), adherence)

    return {
        **stats,
        "weekly": weekly,
        "prediction": prediction,
    }


# ── ML Prediction ────────────────────────────────────────

@router.get("/predict")
def predict(db: Session = Depends(get_db)):
    user = get_or_create_default_user(db)
    now = datetime.now()
    adherence = get_adherence_rate(db, user.id)
    return predict_miss_probability(now.hour, now.weekday(), adherence)


# ── CSV Export ───────────────────────────────────────────

@router.get("/report/csv")
def export_report_csv(db: Session = Depends(get_db)):
    """Export medication history and stats as CSV"""
    user = get_or_create_default_user(db)
    meds = get_medications(db, user.id)
    logs = get_today_logs(db, user.id)
    stats = get_dashboard_stats(db, user.id)
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header section: Stats
    writer.writerow(["MedTrack AI - Medication Report"])
    writer.writerow(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow([])
    
    writer.writerow(["SUMMARY STATISTICS"])
    writer.writerow(["Adherence Rate (%)", stats.get("adherence_rate", 0)])
    writer.writerow(["Total Doses", stats.get("total_doses", 0)])
    writer.writerow(["Doses Taken", stats.get("taken", 0)])
    writer.writerow(["Doses Missed", stats.get("missed", 0)])
    writer.writerow([])
    
    # Medications section
    writer.writerow(["MEDICATIONS"])
    writer.writerow(["ID", "Medication", "Dosage", "Time"])
    for med in meds:
        writer.writerow([med.id, med.name, med.dosage, med.time])
    writer.writerow([])
    
    # Today's logs section
    writer.writerow(["TODAY'S DOSE LOG"])
    writer.writerow(["ID", "Medication ID", "Status", "Time"])
    for log in logs:
        writer.writerow([log.id, log.medication_id, log.status, str(log.scheduled_time)])
    
    # Convert to bytes
    csv_bytes = output.getvalue().encode("utf-8")
    
    return StreamingResponse(
        iter([csv_bytes]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=medtrack_report.csv"}
    )

# ── Chatbot ───────────────────────────────────────────────

@router.post("/chat")
async def chat(payload: ChatMessage, db: Session = Depends(get_db)):
    import asyncio
    user = get_or_create_default_user(db)
    await asyncio.sleep(2)  # Simulate network latency for typing indicator
    response = process_chat(db, user.id, payload.message)
    return {"response": response}
