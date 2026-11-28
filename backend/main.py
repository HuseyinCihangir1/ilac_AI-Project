import sys
from pathlib import Path

# Ensure project root is always in sys.path before any local imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import logging
from datetime import datetime, date
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.config import PROSPEKTUS_DIR
from backend.database import get_db, init_db
from backend.models import Medication, DoseLog
from backend.schemas import (
    MedicationCreate,
    MedicationUpdate,
    MedicationResponse,
    DailyDoseItem,
    DoseTakeResponse,
    VisionExtractResponse,
    RAGQueryRequest,
    RAGQueryResponse,
)
from backend.services.ollama_service import ollama_service
from backend.services.rag_service import rag_service

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ilacai-backend")

# Initialize FastAPI app
app = FastAPI(
    title="İlaçAI - İlaç Takip ve Akıllı İlaç Asistanı API",
    description="60 yaş ve üzeri bireyler için kıdemli yaşlı dostu İlaç Takip ve RAG Asistanı REST API",
    version="1.0.0"
)

# CORS Middleware (Allows Streamlit and Android apps to connect from any origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_origin_regex=".*",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_cors_headers(request, call_next):
    if request.method == "OPTIONS":
        from starlette.responses import Response
        response = Response(status_code=204)
    else:
        response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    return response


@app.get("/apk")
@app.get("/download")
async def download_apk():
    """Serves the latest signed release APK directly over Wi-Fi for Android phones."""
    apk_path = PROJECT_ROOT / "android" / "app" / "build" / "outputs" / "apk" / "release" / "app-release.apk"
    if apk_path.exists():
        return FileResponse(apk_path, media_type="application/vnd.android.package-archive", filename="IlacAI.apk")
    raise HTTPException(status_code=404, detail="APK dosyası bulunamadı.")


# Initialize database tables on import
init_db()


@app.on_event("startup")
def on_startup():
    """Seeds default medications if empty on startup."""
    init_db()
    # Check if database has any medication, if not seed 2 realistic examples
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        count = db.query(Medication).count()
        if count == 0:
            logger.info("Initializing database with default senior-friendly medications...")
            sample_meds = [
                Medication(
                    name="Parol",
                    dosage="500 mg",
                    category="Ağrı Kesici",
                    instructions="Tok karnına",
                    times="09:00, 21:00",
                    notes="Baş ağrısı ve eklem ağrıları için. Bol su ile içiniz."
                ),
                Medication(
                    name="Coraspin",
                    dosage="100 mg",
                    category="Kan Sulandırıcı",
                    instructions="Tok karnına",
                    times="13:00",
                    notes="Öğle yemeği sonrası her gün 1 tablet bütün olarak yutulmalı."
                )
            ]
            db.add_all(sample_meds)
            db.commit()
            logger.info("Default medications seeded successfully.")
    finally:
        db.close()


# ============================================================================
# Health & Status Endpoint
# ============================================================================

@app.get("/api/health", tags=["System"])
def fast_health():
    """Ultra-fast instant health check without calling external models."""
    return {"status": "ok", "app": "İlaçAI"}


@app.get("/", tags=["System"])
def root_status():
    """System health check and connected AI model statuses."""
    ollama_ok = ollama_service.is_available()
    models = ollama_service.list_models() if ollama_ok else []
    return {
        "status": "online",
        "app_name": "İlaçAI API",
        "version": "1.0.0",
        "ollama_connected": ollama_ok,
        "ollama_models": models,
        "prospektus_count": len(rag_service.chunks),
        "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


# ============================================================================
# Medication Endpoints (CRUD)
# ============================================================================

@app.get("/api/medications", response_model=List[MedicationResponse], tags=["Medications"])
def get_all_medications(active_only: bool = True, db: Session = Depends(get_db)):
    """List all registered medications."""
    query = db.query(Medication)
    if active_only:
        query = query.filter(Medication.is_active == True)
    return query.order_by(Medication.name.asc()).all()


@app.post("/api/medications", response_model=MedicationResponse, status_code=status.HTTP_201_CREATED, tags=["Medications"])
def create_medication(payload: MedicationCreate, db: Session = Depends(get_db)):
    """Add a new medication manually or from image extraction."""
    med = Medication(
        name=payload.name.strip(),
        dosage=payload.dosage.strip(),
        category=payload.category.strip(),
        instructions=payload.instructions.strip(),
        times=payload.times.strip(),
        notes=payload.notes.strip(),
        is_active=payload.is_active
    )
    db.add(med)
    db.commit()
    db.refresh(med)
    return med


@app.get("/api/medications/{med_id}", response_model=MedicationResponse, tags=["Medications"])
def get_medication_by_id(med_id: int, db: Session = Depends(get_db)):
    """Get details of a specific medication."""
    med = db.query(Medication).filter(Medication.id == med_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="İlaç bulunamadı.")
    return med


@app.put("/api/medications/{med_id}", response_model=MedicationResponse, tags=["Medications"])
def update_medication(med_id: int, payload: MedicationUpdate, db: Session = Depends(get_db)):
    """Update medication details."""
    med = db.query(Medication).filter(Medication.id == med_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="İlaç bulunamadı.")

    for field, value in payload.dict(exclude_unset=True).items():
        setattr(med, field, value)

    db.commit()
    db.refresh(med)
    return med


@app.delete("/api/medications/{med_id}", tags=["Medications"])
def delete_medication(med_id: int, db: Session = Depends(get_db)):
    """Delete a medication and its associated dose logs."""
    med = db.query(Medication).filter(Medication.id == med_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="İlaç bulunamadı.")
    db.delete(med)
    db.commit()
    return {"message": f"{med.name} başarıyla silindi.", "med_id": med_id}


# ============================================================================
# Daily Dose & "Aldım" Tracking Endpoints
# ============================================================================

@app.get("/api/doses/today", response_model=List[DailyDoseItem], tags=["Doses"])
def get_today_doses(db: Session = Depends(get_db)):
    """
    Returns today's scheduled doses in chronological order.
    Automatically generates pending DoseLog records for today if not already existing.
    """
    today_str = date.today().strftime("%Y-%m-%d")
    medications = db.query(Medication).filter(Medication.is_active == True).all()

    today_items: List[DailyDoseItem] = []

    for med in medications:
        # Times are stored as "09:00, 21:00"
        time_list = [t.strip() for t in med.times.split(",") if t.strip()]
        for t in time_list:
            # Check if DoseLog already exists for this medication, date, and time
            dose_log = db.query(DoseLog).filter(
                DoseLog.medication_id == med.id,
                DoseLog.scheduled_date == today_str,
                DoseLog.scheduled_time == t
            ).first()

            if not dose_log:
                dose_log = DoseLog(
                    medication_id=med.id,
                    scheduled_date=today_str,
                    scheduled_time=t,
                    status="BEKLIYOR"
                )
                db.add(dose_log)
                db.commit()
                db.refresh(dose_log)

            today_items.append(
                DailyDoseItem(
                    dose_id=dose_log.id,
                    medication_id=med.id,
                    medication_name=med.name,
                    dosage=med.dosage or "",
                    instructions=med.instructions or "Farketmez",
                    category=med.category or "",
                    scheduled_time=t,
                    status=dose_log.status,
                    taken_at=dose_log.taken_at
                )
            )

    # Sort doses chronologically by scheduled time
    today_items.sort(key=lambda x: x.scheduled_time)
    return today_items


@app.post("/api/doses/{dose_id}/take", response_model=DoseTakeResponse, tags=["Doses"])
def take_dose(dose_id: int, db: Session = Depends(get_db)):
    """
    Marks a scheduled dose as taken ('ALINDI') with current timestamp.
    """
    dose_log = db.query(DoseLog).filter(DoseLog.id == dose_id).first()
    if not dose_log:
        raise HTTPException(status_code=404, detail="Doz kaydı bulunamadı.")

    now = datetime.now()
    dose_log.status = "ALINDI"
    dose_log.taken_at = now
    db.commit()
    db.refresh(dose_log)

    med_name = dose_log.medication.name if dose_log.medication else "İlaç"
    return DoseTakeResponse(
        dose_id=dose_log.id,
        status=dose_log.status,
        taken_at=dose_log.taken_at,
        message=f"Tebrikler! {med_name} dozu saat {now.strftime('%H:%M')}'de alındı olarak kaydedildi."
    )


@app.post("/api/doses/{dose_id}/undo", tags=["Doses"])
def undo_dose(dose_id: int, db: Session = Depends(get_db)):
    """Undo taken dose back to pending state."""
    dose_log = db.query(DoseLog).filter(DoseLog.id == dose_id).first()
    if not dose_log:
        raise HTTPException(status_code=404, detail="Doz kaydı bulunamadı.")
    dose_log.status = "BEKLIYOR"
    dose_log.taken_at = None
    db.commit()
    return {"message": "Doz durumu 'Bekliyor' olarak güncellendi.", "dose_id": dose_id}


# ============================================================================
# Vision (Ollama moondream) Endpoint
# ============================================================================

@app.post("/api/medications/extract-info", response_model=VisionExtractResponse, tags=["AI Services"])
async def extract_medication_from_image(file: UploadFile = File(...)):
    """
    Receives an uploaded medicine box photo, passes it to Ollama 'moondream' model,
    and returns detected medicine name, dosage, category and instructions.
    """
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Boş dosya yüklendi.")

        result = ollama_service.extract_medicine_from_image(content)
        return VisionExtractResponse(
            name=result.get("name", ""),
            dosage=result.get("dosage", ""),
            category=result.get("category", ""),
            instructions=result.get("instructions", "Farketmez"),
            raw_response=result.get("raw_response", "")
        )
    except Exception as e:
        logger.error(f"Image extraction error: {e}")
        raise HTTPException(status_code=500, detail=f"Görsel analiz edilirken hata oluştu: {str(e)}")


# ============================================================================
# RAG (Ollama qwen2.5:1.5b) & Prospectus Endpoints
# ============================================================================

@app.post("/api/rag/ask", response_model=RAGQueryResponse, tags=["AI Services"])
def ask_assistant(payload: RAGQueryRequest):
    """
    Answers elderly medication questions using RAG (indexed prospectuses) and Ollama Qwen2.5:1.5b.
    """
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Soru metni boş olamaz.")

    res = rag_service.answer_question(payload.question, payload.history)
    return RAGQueryResponse(
        question=res["question"],
        answer=res["answer"],
        sources=res.get("sources", [])
    )


@app.get("/api/prospektus/list", tags=["AI Services"])
def list_prospektus_files():
    """List available leaflets in prospektusler/ folder."""
    files = []
    if PROSPEKTUS_DIR.exists():
        for p in PROSPEKTUS_DIR.glob("*"):
            if p.suffix.lower() in [".txt", ".pdf"]:
                files.append({
                    "filename": p.name,
                    "size_bytes": p.stat().st_size
                })
    return {"files": files, "indexed_chunks": len(rag_service.chunks)}


@app.post("/api/prospektus/upload", tags=["AI Services"])
async def upload_prospektus(file: UploadFile = File(...)):
    """Upload a new prospectus TXT or PDF file and re-index RAG system."""
    ext = Path(file.filename).suffix.lower()
    if ext not in [".txt", ".pdf"]:
        raise HTTPException(status_code=400, detail="Sadece .txt veya .pdf dosyaları yüklenebilir.")

    save_path = PROSPEKTUS_DIR / file.filename
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    # Re-index
    rag_service.reload_documents()

    return {
        "message": f"{file.filename} başarıyla yüklendi ve akıllı asistan hafızasına eklendi.",
        "filename": file.filename,
        "total_chunks": len(rag_service.chunks)
    }


if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    # Ensure root is in path
    root_dir = Path(__file__).resolve().parent.parent
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)

