import os
import logging
from typing import Dict, Any, List, Optional
import requests

logger = logging.getLogger(__name__)

ENV_URL = os.getenv("FASTAPI_URL")
CANDIDATE_URLS = [ENV_URL] if ENV_URL else ["http://127.0.0.1:8000", "http://localhost:8000"]


class IlacAIClient:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or CANDIDATE_URLS[0]
        self.candidate_urls = CANDIDATE_URLS

    def get_system_status(self) -> Dict[str, Any]:
        """Check FastAPI backend and Ollama connectivity with auto host detection."""
        # Check candidate URLs to find active backend
        for url in self.candidate_urls:
            try:
                # Fast ping to dedicated lightweight endpoint
                ping = requests.get(f"{url}/api/health", timeout=1.5)
                if ping.status_code == 200:
                    self.base_url = url
                    # Try to fetch full info from root
                    try:
                        resp = requests.get(f"{self.base_url}/", timeout=3)
                        if resp.status_code == 200:
                            return resp.json()
                    except Exception:
                        pass
                    return {"status": "online", "ollama_connected": False, "prospektus_count": 0}
            except Exception:
                continue

        return {"status": "offline", "ollama_connected": False, "prospektus_count": 0}

    def get_today_doses(self) -> List[Dict[str, Any]]:
        """Fetch today's scheduled doses ordered chronologically."""
        try:
            resp = requests.get(f"{self.base_url}/api/doses/today", timeout=5)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            logger.error(f"Failed to fetch today doses: {e}")
        return []

    def take_dose(self, dose_id: int) -> Dict[str, Any]:
        """Mark a specific dose as taken."""
        try:
            resp = requests.post(f"{self.base_url}/api/doses/{dose_id}/take", timeout=5)
            if resp.status_code == 200:
                return resp.json()
            else:
                return {"error": resp.text}
        except Exception as e:
            return {"error": str(e)}

    def undo_dose(self, dose_id: int) -> Dict[str, Any]:
        """Undo a taken dose back to pending."""
        try:
            resp = requests.post(f"{self.base_url}/api/doses/{dose_id}/undo", timeout=5)
            return resp.json() if resp.status_code == 200 else {"error": resp.text}
        except Exception as e:
            return {"error": str(e)}

    def get_all_medications(self) -> List[Dict[str, Any]]:
        """List registered medications."""
        try:
            resp = requests.get(f"{self.base_url}/api/medications", timeout=5)
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            logger.error(f"Failed to fetch medications: {e}")
        return []

    def create_medication(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Add a new medication."""
        try:
            resp = requests.post(f"{self.base_url}/api/medications", json=data, timeout=5)
            if resp.status_code in [200, 201]:
                return resp.json()
            return {"error": resp.text}
        except Exception as e:
            return {"error": str(e)}

    def delete_medication(self, med_id: int) -> bool:
        """Delete medication by id."""
        try:
            resp = requests.delete(f"{self.base_url}/api/medications/{med_id}", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False

    def extract_from_image(self, file_bytes: bytes, filename: str = "medicine.jpg") -> Dict[str, Any]:
        """Send image to moondream model for OCR/vision analysis."""
        try:
            files = {"file": (filename, file_bytes, "image/jpeg")}
            resp = requests.post(f"{self.base_url}/api/medications/extract-info", files=files, timeout=60)
            if resp.status_code == 200:
                return resp.json()
            return {"error": resp.text}
        except Exception as e:
            return {"error": str(e)}

    def ask_rag(self, question: str, history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        """Ask question to intelligent prospectus assistant."""
        try:
            payload = {"question": question, "history": history or []}
            resp = requests.post(f"{self.base_url}/api/rag/ask", json=payload, timeout=60)
            if resp.status_code == 200:
                return resp.json()
            return {"answer": f"Sunucu hatası ({resp.status_code}). Lütfen tekrar deneyiniz.", "sources": []}
        except Exception as e:
            return {"answer": f"Bağlantı hatası: {str(e)}", "sources": []}

    def get_prospektus_list(self) -> List[Dict[str, Any]]:
        """List uploaded leaflets."""
        try:
            resp = requests.get(f"{self.base_url}/api/prospektus/list", timeout=5)
            if resp.status_code == 200:
                return resp.json().get("files", [])
        except Exception:
            pass
        return []

    def upload_prospektus(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """Upload a new prospectus TXT or PDF file."""
        try:
            files = {"file": (filename, file_bytes, "application/octet-stream")}
            resp = requests.post(f"{self.base_url}/api/prospektus/upload", files=files, timeout=30)
            if resp.status_code == 200:
                return resp.json()
            return {"error": resp.text}
        except Exception as e:
            return {"error": str(e)}


client = IlacAIClient()
