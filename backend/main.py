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
from backend.models import Medication, DoseLog, UserProfile
from backend.schemas import (
    MedicationCreate,
    MedicationUpdate,
    MedicationResponse,
    DailyDoseItem,
    DoseTakeResponse,
    VisionExtractResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    UserProfileCreate,
    UserProfileResponse,
    DrugFactsResponse,
    ProspectusSummaryRequest,
    ProspectusSummaryResponse,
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


# ============================================================================
# User Profile Endpoints (Database Persisted across Re-installs)
# ============================================================================

@app.post("/api/profile", response_model=UserProfileResponse, tags=["User Profile"])
def save_or_update_profile(profile_in: UserProfileCreate, db: Session = Depends(get_db)):
    """Save or update user profile in SQLite database."""
    email = profile_in.email.strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="Geçerli bir e-posta adresi gereklidir.")
    profile = db.query(UserProfile).filter(UserProfile.email == email).first()
    if profile:
        if profile_in.name is not None:
            profile.name = profile_in.name.strip()
        profile.updated_at = datetime.utcnow()
    else:
        profile = UserProfile(email=email, name=profile_in.name.strip() if profile_in.name else "")
        db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@app.get("/api/profile/latest", response_model=Optional[UserProfileResponse], tags=["User Profile"])
def get_latest_profile(db: Session = Depends(get_db)):
    """Returns the most recently updated or logged-in user profile (for auto-restoring after app reinstallation)."""
    profile = db.query(UserProfile).order_by(UserProfile.updated_at.desc(), UserProfile.id.desc()).first()
    return profile


@app.get("/api/profile", response_model=UserProfileResponse, tags=["User Profile"])
def get_profile_by_email(email: str, db: Session = Depends(get_db)):
    """Look up profile by email."""
    profile = db.query(UserProfile).filter(UserProfile.email == email.strip().lower()).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profil bulunamadı.")
    return profile


# ============================================================================
# Prospectus Read & Mobile Book Endpoints
# ============================================================================

@app.get("/api/prospektus/read/{med_name}", tags=["AI Services"])
def read_prospektus(med_name: str):
    """
    Returns full leaflet text formatted for clean mobile book reading.
    Matches filename case-insensitively in prospektusler/ directory.
    """
    clean_name = med_name.strip().lower()
    matched_file = None

    if PROSPEKTUS_DIR.exists():
        for f in PROSPEKTUS_DIR.glob("*"):
            if f.suffix.lower() == ".txt":
                if clean_name in f.stem.lower() or f.stem.lower() in clean_name:
                    matched_file = f
                    break

    if matched_file and matched_file.exists():
        try:
            with open(matched_file, "r", encoding="utf-8") as file:
                content = file.read()
            return {
                "medication_name": med_name,
                "filename": matched_file.name,
                "content": content
            }
        except Exception as e:
            logger.error(f"Error reading file {matched_file}: {e}")

    # Fallback: search chunks in rag_service
    matching_chunks = [c for c in rag_service.chunks if clean_name in c.filename.lower() or clean_name in c.title.lower()]
    if matching_chunks:
        full_text = "\n\n".join([f"📖 {c.title}\n{c.content}" for c in matching_chunks])
        return {
            "medication_name": med_name,
            "filename": matching_chunks[0].filename,
            "content": full_text
        }

    # If no local file, generate standard medical leaflet format
    default_text = (
        f"İLAÇ ADI: {med_name.upper()}\n\n"
        f"KULLANIM TALİMATI:\n"
        f"Bu ilaç doktorunuzun ve eczacınızın önerdiği doz ve saatlerde alınmalıdır. Tabletleri bir bardak su ile çiğnemeden yutunuz.\n\n"
        f"AÇ / TOK DURUMU:\n"
        f"Mide rahatsızlığı yaşamamak adına genellikle yemeklerden sonra tok karnına alınması tavsiye edilir.\n\n"
        f"ÖNEMLİ UYARILAR:\n"
        f"- Tedavinizi hekiminize danışmadan aniden kesmeyiniz.\n"
        f"- Çocukların ve evcil hayvanların ulaşamayacağı, 25°C altındaki oda sıcaklığında saklayınız.\n"
        f"- Beklenmeyen bir etki görüldüğünde doktorunuza başvurunuz."
    )
    return {
        "medication_name": med_name,
        "filename": f"{clean_name}.txt",
        "content": default_text
    }


@app.post("/api/prospektus/summarize", response_model=ProspectusSummaryResponse, tags=["AI Services"])
def summarize_prospektus(payload: ProspectusSummaryRequest):
    """
    Summarizes medication leaflet using local Ollama qwen2.5:1.5b with resilient fallback.
    Outputs structured summary, usage guide, and warnings for mobile book reading.
    """
    med_name = payload.medication_name.strip()
    clean_name = med_name.lower()

    # Find prospectus content
    prospektus_text = ""
    if PROSPEKTUS_DIR.exists():
        for f in PROSPEKTUS_DIR.glob("*"):
            if f.suffix.lower() == ".txt" and (clean_name in f.stem.lower() or f.stem.lower() in clean_name):
                try:
                    with open(f, "r", encoding="utf-8") as file:
                        prospektus_text = file.read()
                    break
                except Exception:
                    pass

    if not prospektus_text:
        matching_chunks = [c for c in rag_service.chunks if clean_name in c.filename.lower() or clean_name in c.title.lower()]
        if matching_chunks:
            prospektus_text = "\n\n".join([f"{c.title}: {c.content}" for c in matching_chunks])

    # If we have Ollama running, call Qwen
    prompt = (
        f"Aşağıdaki {med_name} ilacı prospektüsünü yaşlı bir bireyin kolay okuyup anlayabileceği şekilde özetle.\n\n"
        f"PROSPEKTÜS METNİ:\n{prospektus_text[:2000] if prospektus_text else med_name + ' ilacı genel kullanım bilgileri'}\n\n"
        f"Lütfen yanıtını tam olarak şu 3 başlık altında ver:\n"
        f"1. NE İÇİN KULLANILIR: (1-2 net cümle)\n"
        f"2. NASIL KULLANILIR: (Aç/tok, saat, çiğneme vb.)\n"
        f"3. DİKKAT EDİLECEK UYARILAR: (Yaşlılar için uyarılar, bırakma kuralları vb.)"
    )
    ai_summary = ollama_service.generate_chat_response(
        prompt=prompt,
        system_prompt="Sen yaşlılar için prospektüsleri çok sade, anlaşılır ve güvenli özetleyen uzman bir klinik eczacısın."
    )

    if ai_summary and len(ai_summary.strip()) > 30:
        return ProspectusSummaryResponse(
            medication_name=med_name,
            summary=ai_summary,
            usage_guide="Doktorunuzun belirttiği dozda ve tok karnına bol su ile alınız.",
            warnings="İlacınızı aniden kesmeyiniz; herhangi bir yan etkide doktorunuza başvurunuz."
        )

    # Resilient fallback summary based on prospectus text
    if clean_name == "paxera" or "paxera" in clean_name:
        return ProspectusSummaryResponse(
            medication_name="Paxera",
            summary=(
                "🌿 **Paxera (Paroksetin):** Majör depresyon, yaygın anksiyete (kaygı), panik bozukluk ve sosyal fobi tedavisinde kullanılan etkili bir antidepresandır. Beyindeki serotonin dengesini sağlayarak huzur ve denge kazandırır."
            ),
            usage_guide=(
                "⏰ **Kullanım Kuralı:** Genellikle günde tek doz olarak tercihen SABAH saatlerinde ve mide bulantısını önlemek için TOK KARNINA kahvaltıyla bir bardak su ile bütün yutulmalıdır. Tabletler çiğnenmemeli veya ezilmemelidir."
            ),
            warnings=(
                "⚠️ **Önemli Uyarılar:**\n"
                "• İlaç birdenbire aniden KESİLMEMELİDİR. Aniden bırakılırsa elektrik çarpması hissi, baş dönmesi ve şiddetli huzursuzluk yapabilir.\n"
                "• 60 yaş üzeri kıdemli bireylerde günlük doz 40 mg'ı aşmamalıdır.\n"
                "• Tedavi süresince kesinlikle alkol kullanılmamalıdır."
            )
        )
    elif clean_name == "parol" or "parol" in clean_name:
        return ProspectusSummaryResponse(
            medication_name="Parol",
            summary="🌿 **Parol (Parasetamol):** Hafif ve orta şiddetteki ağrıları (baş, diş, eklem) dindiren ve ateşi düşüren güvenilir bir ilaçtır. Mideye zarar verme riski düşüktür.",
            usage_guide="⏰ **Kullanım Kuralı:** Tok karnına, bir bardak su ile alınmalıdır. Günde en fazla 4000 mg (8 tablet) alınabilir.",
            warnings="⚠️ **Önemli Uyarılar:** Karaciğer sağlığı için günlük maksimum dozu asla aşmayınız. Alkol ile birlikte kullanmayınız."
        )
    elif clean_name == "coraspin" or "coraspin" in clean_name:
        return ProspectusSummaryResponse(
            medication_name="Coraspin",
            summary="🌿 **Coraspin (Asetilsalisilik Asit):** Kan sulandırıcıdır. Kalp krizi ve inme (felç) riskini önlemek için pıhtı oluşumunu engeller.",
            usage_guide="⏰ **Kullanım Kuralı:** Günde 1 kez tok karnına, bir bardak bol su ile ÇİĞNENMEDEN bütün olarak yutulmalıdır.",
            warnings="⚠️ **Önemli Uyarılar:** Mide kanaması riskine karşı mutlaka tok karnına alınmalıdır. Diş çekimi veya cerrahi müdahale öncesi doktorunuza bildiriniz."
        )
    elif clean_name == "glifor" or "glifor" in clean_name:
        return ProspectusSummaryResponse(
            medication_name="Glifor",
            summary="🌿 **Glifor (Metformin):** Tip 2 diyabet (şeker) hastalarında kan şekerini dengede tutmak için kullanılır.",
            usage_guide="⏰ **Kullanım Kuralı:** Mide yanması ve ishal yapmaması için YEMEKLE BİRLİKTE veya yemekten hemen sonra alınmalıdır.",
            warnings="⚠️ **Önemli Uyarılar:** Böbrek sağlığınız için bol su tüketiniz. Şiddetli halsizlik veya nefes darlığında doktora danışınız."
        )
    else:
        return ProspectusSummaryResponse(
            medication_name=med_name,
            summary=f"🌿 **{med_name}:** Doktorunuz tarafından sağlığınızı desteklemek amacıyla reçete edilmiştir. Düzenli kullanım en yüksek faydayı sağlar.",
            usage_guide="⏰ **Kullanım Kuralı:** Her gün aynı saatte, tercihen tok karnına ve bir bardak dolusu ılık su ile alınız.",
            warnings="⚠️ **Önemli Uyarılar:** İlacınızı hekiminize danışmadan kesmeyiniz veya dozunu değiştirmeyiniz."
        )


# ============================================================================
# 3 Pencereli İlaç Özellikleri Endpoint (Faydaları, Zararları, Eksiklik Belirtileri)
# ============================================================================

COMMON_DRUG_FACTS = {
    "paxera": {
        "benefits": [
            "Majör depresyon, yaygın anksiyete (kaygı), panik bozukluk ve sosyal fobi tedavisinde klinik olarak yüksek başarı sağlar.",
            "Beyindeki serotonin seviyesini dengeleyerek kişinin ruh halini, yaşam enerjisini ve genel duygusal stabilitesini kademeli olarak yükseltir.",
            "Panik atak nöbetlerinin sıklığını, şiddetini ve kaygıya bağlı fiziksel semptomları (çarpıntı, titreme vb.) belirgin biçimde hafifletir."
        ],
        "harms": [
            "Doktor onayı olmadan gereksiz veya aşırı dozda kullanılması hayati risk taşıyan Serotonin Sendromu'na yol açabilir.",
            "İlacın aniden birdenbire kesilmesi durumunda şiddetli baş dönmesi, elektrik çarpması hissi, uykusuzluk ve yoğun kaygı nüksü görülür.",
            "Alkol ile birlikte tüketildiğinde şiddetli uyku hali, sedasyon ve sersemlik yapar; refleksleri zayıflatır."
        ],
        "deficiency_symptoms": [
            "Hedef nörotransmitter olan serotonin azaldığında kronik mutsuzluk, tahammülsüzlük ve sebepsiz keder hali oluşur.",
            "Uyku döngüsünde bozulmalar, derin uykuya geçememe ve sabahları yorgun uyanma sıklaşır.",
            "Yoğun iç huzursuzluğu, sürekli kötü bir şey olacakmış gibi hissetme ve ani panik nöbetleri tetiklenir."
        ]
    },
    "parol": {
        "benefits": [
            "Hafif ve orta şiddetteki baş ağrısı, diş ağrısı, kas ve eklem ağrılarını güvenle ve hızla dindirir.",
            "Ateşli enfeksiyon hastalıklarında vücut ısısını güvenli şekilde düşürür ve kırgınlığı alır.",
            "Mide mukozasına diğer ağrı kesicilere kıyasla zarar vermez; mide hassasiyeti olanlar için ilk tercihtir."
        ],
        "harms": [
            "Günde 4000 mg (8 tablet) üzerinde aşırı dozda alınması akut karaciğer yetmezliğine ve kalıcı hasara sebep olabilir.",
            "Gereksiz yere haftalarca her gün alınması böbrek fonksiyonları üzerinde gizli yük oluşturabilir.",
            "Alkol ile birlikte tüketildiğinde karaciğer toksisitesi riski katlanarak artar."
        ],
        "deficiency_symptoms": [
            "Vücudun ağrı eşiği düştüğünde ve inflamasyon arttığında hafif temaslar bile ağrılı hissedilebilir.",
            "Enfeksiyon durumlarında prostaglandin seviyesinin artmasıyla kontrolsüz yüksek ateş ve yaygın eklem sızıları baş gösterir."
        ]
    },
    "coraspin": {
        "benefits": [
            "Trombositlerin kümeleşmesini engelleyerek damar tıkanıklığı ve pıhtı oluşumu riskini belirgin şekilde azaltır.",
            "Kalp krizi ve felç (inme) riskine karşı hayati koruma kalkanı oluşturur.",
            "Damar sertliği (ateroskleroz) olan bireylerde kan dolaşımının rahat akmasını destekler."
        ],
        "harms": [
            "Gereksiz veya hekim kontrolü dışında kullanıldığında mide mukozasında ülser ve gastrointestinal kanamalara yol açabilir.",
            "Ufak yaralanmalarda veya ameliyat/diş çekimi işlemlerinde kanamanın durmasını geciktirir.",
            "Aspirin alerjisi veya astımı olan kişilerde bronkospazm ve alerjik reaksiyon tetikleyebilir."
        ],
        "deficiency_symptoms": [
            "Kanın aşırı pıhtılaşma eğiliminde (hiperkoagülabilite) damar içi pıhtı ve dolaşım tıkanıklığı riski yükselir."
        ]
    },
    "glifor": {
        "benefits": [
            "Tip 2 diyabet hastalarında insülin duyarlılığını artırarak açlık ve tokluk kan şekeri seviyelerini dengeler.",
            "Karaciğerin gereksiz glikoz üretimini baskılar ve bağırsaklardan şeker emilimini yavaşlatır.",
            "Kilo aldırmayan, kalp-damar sağlığını destekleyen güvenilir bir antidiyabetiktir."
        ],
        "harms": [
            "Aşırı doz veya böbrek/karaciğer yetmezliği zemininde kullanıldığında nadir fakat tehlikeli Laktik Asidoz tablosuna yol açabilir.",
            "Aç karnına alındığında şişkinlik, ishal, gaz ve mide kramplarına neden olabilir.",
            "Uzun süreli kontrolsüz kullanımında B12 vitamini emilimini azaltarak B12 eksikliği yaratabilir."
        ],
        "deficiency_symptoms": [
            "İnsülin direnci ve diyabet kontrolsüz kaldığında aşırı susama, sık idrara çıkma, halsizlik ve bulanık görme ortaya çıkar."
        ]
    },
    "aprol": {
        "benefits": [
            "Güçlü anti-inflamatuar etkisiyle artrit, gut, romatizma ve şiddetli kas ağrılarında hızlı rahatlama sağlar.",
            "Eklem şişliklerini, sertliğini ve hareket kısıtlılığını etkili bir şekilde azaltır.",
            "Uzun etki süresi sayesinde günde 1-2 doz ile gün boyu ağrı kontrolü sunar."
        ],
        "harms": [
            "Mide koruyucu olmadan aç karnına kullanıldığında mide kanaması ve ülser riski yüksektir.",
            "Tansiyon kontrolünü bozabilir ve vücutta sıvı tutulmasına (ödem) neden olabilir.",
            "Böbrek kan akımını azaltabileceğinden böbrek rahatsızlığı olanlarda dikkatle kullanılmalıdır."
        ],
        "deficiency_symptoms": [
            "Eklem kıkırdağı ve doku iltihabı arttığında dayanılmaz eklem tutukluğu ve yangı belirtileri nükseder."
        ]
    }
}


@app.get("/api/medications/drug-facts", response_model=DrugFactsResponse, tags=["AI Services"])
def get_drug_facts(name: str):
    """
    Returns 3 structured windows of information:
    1. Faydaları (Benefits)
    2. Gereksiz Kullanım Zararları (Harms / Risks)
    3. Eksiklik Belirtileri (Deficiency Symptoms / Target chemical depletion)
    """
    clean = name.strip().lower()

    for key, data in COMMON_DRUG_FACTS.items():
        if key in clean or clean in key:
            return DrugFactsResponse(
                medication=name,
                benefits=data["benefits"],
                harms=data["harms"],
                deficiency_symptoms=data["deficiency_symptoms"]
            )

    # General medical synthesis for other medicines / supplements
    return DrugFactsResponse(
        medication=name,
        benefits=[
            f"{name}, hekim kontrolünde kullanıldığında vücutta hedeflenen semptomların hafifletilmesine ve organ fonksiyonlarının korunmasına yardımcı olur.",
            "Düzenli ve reçete edilen saatlerde alındığında biyoyararlanımı maksimuma ulaşır.",
            "Hastalığın ilerlemesini önleyerek yaşam kalitesini artırır."
        ],
        harms=[
            "Doktor önerisi olmadan gereksiz veya aşırı dozda kullanılması karaciğer ve böbrekler üzerinde aşırı yük oluşturabilir.",
            "Farklı ilaçlarla kontrolsüz etkileşime girerek beklenmedik yan etkilere yol açabilir.",
            "Gereksiz kullanım durumunda vücutta tolerans gelişebilir ve ilacın gerçek ihtiyaç anındaki etkinliği azalabilir."
        ],
        deficiency_symptoms=[
            "İlacın tedavi ettiği etken madde veya vitamin/mineral seviyesi azaldığında ilgili hastalığa ait belirtiler nükseder.",
            "Vücutta direnç kaybı, yorgunluk ve hedef dokularda fonksiyon gerilemesi gözlemlenebilir."
        ]
    )



if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    # Ensure root is in path
    root_dir = Path(__file__).resolve().parent.parent
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)

