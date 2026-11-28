import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import json
import re
import base64
import logging
from typing import Dict, Any, Optional
import requests
from backend.config import OLLAMA_BASE_URL, OLLAMA_VISION_MODEL, OLLAMA_LLM_MODEL

logger = logging.getLogger(__name__)


class OllamaService:
    def __init__(self, base_url: str = OLLAMA_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.vision_model = OLLAMA_VISION_MODEL
        self.llm_model = OLLAMA_LLM_MODEL

    def is_available(self) -> bool:
        """Check if local Ollama server is accessible."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=3)
            return resp.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list:
        """List models installed in local Ollama."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=4)
            if resp.status_code == 200:
                data = resp.json()
                return [m.get("name", "") for m in data.get("models", [])]
        except Exception as e:
            logger.warning(f"Failed to list Ollama models: {e}")
        return []

    def extract_medicine_from_image(self, image_bytes: bytes) -> Dict[str, str]:
        """
        Uses moondream vision model to detect medicine name, dosage, and details
        from an uploaded medicine box photo.
        """
        if not self.is_available():
            logger.warning("Ollama is not accessible. Using fallback parser.")
            return {
                "name": "",
                "dosage": "",
                "category": "",
                "instructions": "Farketmez",
                "raw_response": "Ollama sunucusuna ulaşılamadı. Lütfen Ollama'nın çalıştığından emin olun."
            }

        base64_image = base64.b64encode(image_bytes).decode("utf-8")

        prompt = (
            "Analyze this medicine package or prescription photo. "
            "Identify: 1) Medicine brand name (e.g. Parol, Aprol, Glifor, Aspirin), "
            "2) Dosage/mg (e.g. 500 mg, 1000 mg, 100 mg), "
            "3) Category (e.g. Ağrı Kesici, Diyabet, Tansiyon, Kan Sulandırıcı), "
            "4) Instructions (Aç karnına, Tok karnına, Farketmez). "
            "Return ONLY a clean JSON object with keys: "
            '{"name": "...", "dosage": "...", "category": "...", "instructions": "..."}'
        )

        payload = {
            "model": self.vision_model,
            "prompt": prompt,
            "images": [base64_image],
            "stream": False,
            "options": {
                "temperature": 0.1
            }
        }

        try:
            resp = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=60)
            if resp.status_code == 200:
                raw_text = resp.json().get("response", "").strip()
                parsed = self._parse_vision_response(raw_text)
                parsed["raw_response"] = raw_text
                return parsed
            else:
                logger.error(f"Ollama vision request failed: {resp.status_code} - {resp.text}")
        except Exception as e:
            logger.error(f"Error calling Ollama vision: {e}")

        # Fallback empty extraction
        return {
            "name": "",
            "dosage": "",
            "category": "",
            "instructions": "Farketmez",
            "raw_response": "Ollama bağlantısı kurulamadı veya görsel okunamadı."
        }

    def _parse_vision_response(self, text: str) -> Dict[str, str]:
        """Parse JSON or extract fields via regex from model response."""
        result = {
            "name": "",
            "dosage": "",
            "category": "",
            "instructions": "Farketmez"
        }

        # Try direct JSON extraction
        json_match = re.search(r"\{.*?\}", text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                result["name"] = str(data.get("name", "")).strip()
                result["dosage"] = str(data.get("dosage", "")).strip()
                result["category"] = str(data.get("category", "")).strip()
                inst = str(data.get("instructions", "")).strip()
                if "aç" in inst.lower():
                    result["instructions"] = "Aç karnına"
                elif "tok" in inst.lower():
                    result["instructions"] = "Tok karnına"
                elif "yemek" in inst.lower():
                    result["instructions"] = "Yemekle birlikte"
                else:
                    result["instructions"] = "Farketmez"
                return result
            except Exception:
                pass

        # Regex fallback
        name_match = re.search(r"(?:name|ilaç|ilac|medicine)[:\s]+([^\n,]+)", text, re.IGNORECASE)
        if name_match:
            result["name"] = name_match.group(1).replace('"', '').strip()

        mg_match = re.search(r"(\d+\s*(?:mg|ml|mcg|g))", text, re.IGNORECASE)
        if mg_match:
            result["dosage"] = mg_match.group(1).strip()

        if "ağrı" in text.lower() or "pain" in text.lower():
            result["category"] = "Ağrı Kesici"
        elif "şeker" in text.lower() or "diyabet" in text.lower() or "diabet" in text.lower():
            result["category"] = "Şeker / Diyabet"
        elif "tansiyon" in text.lower():
            result["category"] = "Tansiyon"
        elif "kan sulandırıcı" in text.lower() or "aspirin" in text.lower():
            result["category"] = "Kan Sulandırıcı"

        if "aç karnına" in text.lower():
            result["instructions"] = "Aç karnına"
        elif "tok karnına" in text.lower() or "tok" in text.lower():
            result["instructions"] = "Tok karnına"

        # If name is still empty, grab first reasonable word
        if not result["name"]:
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            if lines:
                first_line = lines[0]
                cleaned = re.sub(r"[^a-zA-Z0-9\sğüşıöçĞÜŞİÖÇ]", "", first_line).strip()
                if 2 < len(cleaned) < 30:
                    result["name"] = cleaned

        return result

    def generate_chat_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Call Qwen2.5:1.5b via Ollama generate/chat endpoint."""
        if not self.is_available():
            logger.warning("Ollama is not accessible. Using prospectus rule-based fallback.")
            return ""

        payload = {
            "model": self.llm_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "top_p": 0.9,
                "num_predict": 600
            }
        }
        if system_prompt:
            payload["system"] = system_prompt

        try:
            resp = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=30)
            if resp.status_code == 200:
                return resp.json().get("response", "").strip()
            else:
                logger.error(f"Ollama chat error {resp.status_code}: {resp.text}")
        except Exception as e:
            logger.error(f"Error querying Ollama LLM: {e}")

        return ""


# Singleton instance
ollama_service = OllamaService()
