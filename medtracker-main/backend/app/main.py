from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.core.database import engine, Base  # noqa: E402
from app.models import User, Medication, DoseLog  # noqa: F401, E402
from app.api.routes import router  # noqa: E402

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="MedTrack AI API", version="1.0.0")

# CORS — allow React dev server + physical Android device on local network
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://192.168.222.211:8000",  # Physical device on local network
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {"message": "🩺 MedTrack AI API is running!"}

# --- AI Prescription Extraction ---
import os
from typing import List
from pydantic import BaseModel
from fastapi import File, UploadFile, HTTPException
from google import genai
from google.genai import types

class AI_MedicineExtracted(BaseModel):
    name: str
    dosage: str
    frequency: str
    duration: str

class AI_PrescriptionExtractionResult(BaseModel):
    medicines: List[AI_MedicineExtracted]

def extract_prescription_data(image_path: str) -> AI_PrescriptionExtractionResult:
    api_key = "AIzaSyAN2QPNjwNyhH9YF_x1JVgtdLeLt6HOX50"
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")
    
    client = genai.Client(api_key=api_key)
    
    with open(image_path, "rb") as f:
        image_bytes = f.read()

    ext = os.path.splitext(image_path)[1].lower()
    mime_type = 'image/jpeg'
    if ext == '.png':
        mime_type = 'image/png'
    elif ext == '.pdf':
        mime_type = 'application/pdf'
    
    print(f"Sending {image_path} to Gemini for actual extraction...")
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            "Extract medicine details from this prescription. Return ONLY a valid JSON object matching this exact structure, with no markdown formatting: "
            "{ \"medicines\": [ { \"name\": \"string\", \"dosage\": \"string\", \"frequency\": \"string\", \"duration\": \"string\" } ] }"
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        )
    )
    
    print("Gemini response received.")
    raw_json = response.text.replace("```json", "").replace("```", "").strip()
    return AI_PrescriptionExtractionResult.model_validate_json(raw_json)

@app.post("/api/extract-prescription")
async def extract_prescription(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    
    temp_dir = "temp_uploads"
    os.makedirs(temp_dir, exist_ok=True)
    file_path = os.path.join(temp_dir, file.filename)
    
    try:
        with open(file_path, "wb") as buffer:
            buffer.write(await file.read())
        
        result = extract_prescription_data(file_path)
        return result.model_dump()
    except Exception as e:
        print(f"Extraction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
