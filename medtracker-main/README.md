# 🩺 MedTrack AI: Your Intelligent Medication Companion

[![Flutter](https://img.shields.io/badge/Flutter-02569B?style=for-the-badge&logo=flutter&logoColor=white)](https://flutter.dev)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![Gemini AI](https://img.shields.io/badge/Gemini_AI-8E75C2?style=for-the-badge&logo=google-gemini&logoColor=white)](https://deepmind.google/technologies/gemini/)

**MedTrack AI** is a state-of-the-art medication management system designed to solve the problem of medication non-adherence using Artificial Intelligence. Built for a high-stakes hackathon, this project integrates Google's Gemini AI to automate the tedious process of entering medication schedules and provides users with a dedicated health companion.

---

## 🚀 Key Features

### 📸 AI Prescription Scanning (OCR)
Gone are the days of manual entry. Simply snap a photo of your prescription, and our **Gemini-powered engine** will:
*   Identify Medication Names.
*   Extract Dosages.
*   Auto-populate your schedule with the correct timings.

### 🤖 Smart AI Health Companion
A dedicated chatbot that understands your medication history. Ask it:
*   "What are the side effects of my heart medication?"
*   "Is it safe to take my pills on an empty stomach?"
*   "How am I doing with my adherence this week?"

### 🧠 Behavioral Adherence Prediction
Our backend analyzes your historical data to predict the **probability of missing the next dose**.
*   Early warnings for high-risk gaps.
*   Visual adherence tracking (Taken vs. Missed).

### 🏷️ Role-Based Access (Caretaker & Patient)
*   **Patients:** Manage their own health and receive timely local notifications.
*   **Caretakers:** (Architecture Ready) Monitor family members and ensure they stay on track.

### 📦 Inventory & Refill Management
Automatically tracks "Stock Left" for every medication. High-visibility warnings appear when you're running low, ensuring you never miss a dose due to empty bottles.

---

## 🏗️ Technical Architecture

### **Frontend: Flutter (Material 3)**
*   **Beautiful UI:** Vibrant colors, glassmorphism-inspired components, and smooth micro-animations.
*   **Local Notifications:** Scheduled alerts that work offline.
*   **State Management:** Reactive UI that updates instantly upon AI extraction or manual edits.

### **Backend: FastAPI (Python)**
*   **Gemini 2.0 Integration:** Leveraged for advanced OCR and Natural Language Understanding.
*   **SQLAlchemy ORM:** Clean, efficient database queries following industry best practices.
*   **SQLite:** Zero-config local database for cross-platform portability.

---

## 🛠️ Setup & Installation

### 1. Prerequisites
*   [Flutter SDK](https://docs.flutter.dev/get-started/install)
*   [Python 3.10+](https://www.python.org/downloads/)
*   [Gemini API Key](https://aistudio.google.com/app/apikey)

### 2. Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
# Add your GEMINI_API_KEY to .env
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```bash
cd medtrack_ai
flutter pub get
flutter run
```

---

## 🎨 Design Philosophy
The app prioritizes **Visual Excellence** and **User Engagement**. We avoided generic designs, opting instead for:
- **Inter & Outfit Typography:** For maximum readability.
- **Dynamic Gradients:** To highlight critical health stats.
- **Intuitive UX:** Long-press to Edit/Delete, One-tap AI Scan.

---

