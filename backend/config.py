import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "ilacai.db"
PROSPEKTUS_DIR = BASE_DIR / "prospektusler"

# Database Configuration
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

# Ollama Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "moondream")
OLLAMA_LLM_MODEL = os.getenv("OLLAMA_LLM_MODEL", "qwen2.5:1.5b")

# Ensure prospektus directory exists
PROSPEKTUS_DIR.mkdir(parents=True, exist_ok=True)
