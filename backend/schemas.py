from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# Medication Schemas
class MedicationBase(BaseModel):
    name: str = Field(..., description="İlaç adı")
    dosage: Optional[str] = Field("", description="Dozaj bilgisi (örn: 500 mg, 1 tablet)")
    category: Optional[str] = Field("", description="İlaç türü (örn: Ağrı Kesici, Tansiyon, Şeker)")
    instructions: Optional[str] = Field("Farketmez", description="Kullanım talimatı (Aç karnına, Tok karnına, vb.)")
    times: Optional[str] = Field("09:00", description="Günün kullanım saatleri (örn: 09:00, 21:00)")
    notes: Optional[str] = Field("", description="Ek doktor veya eczacı notları")
    is_active: Optional[bool] = True


class MedicationCreate(MedicationBase):
    pass


class MedicationUpdate(BaseModel):
    name: Optional[str] = None
    dosage: Optional[str] = None
    category: Optional[str] = None
    instructions: Optional[str] = None
    times: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None


class MedicationResponse(MedicationBase):
    id: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Dose Log & Daily Schedule Schemas
class DailyDoseItem(BaseModel):
    dose_id: int
    medication_id: int
    medication_name: str
    dosage: str
    instructions: str
    category: str
    scheduled_time: str
    status: str  # "BEKLIYOR", "ALINDI"
    taken_at: Optional[datetime] = None


class DoseTakeResponse(BaseModel):
    dose_id: int
    status: str
    taken_at: datetime
    message: str


# AI & Vision Schemas
class VisionExtractResponse(BaseModel):
    name: str
    dosage: str
    category: str
    instructions: str
    raw_response: Optional[str] = ""


class RAGQueryRequest(BaseModel):
    question: str
    history: Optional[List[dict]] = None


class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    sources: List[str] = []


# Profile Schemas
class UserProfileCreate(BaseModel):
    email: str
    name: Optional[str] = ""


class UserProfileResponse(BaseModel):
    id: int
    email: str
    name: Optional[str] = ""
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Drug Facts Schemas (3 Pencereli Özellikler)
class DrugFactsResponse(BaseModel):
    medication: str
    benefits: List[str]
    harms: List[str]
    deficiency_symptoms: List[str]


# Prospectus Summary Schemas
class ProspectusSummaryRequest(BaseModel):
    medication_name: str


class ProspectusSummaryResponse(BaseModel):
    medication_name: str
    summary: str
    usage_guide: str
    warnings: str

