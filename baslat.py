import subprocess
import sys
import time
import os
import signal

print("=" * 60)
print("💊 İlaçAI - Kişisel İlaç Takip ve Akıllı Asistan Başlatılıyor...")
print("=" * 60)

# 1. Start FastAPI Backend
print("\n[1/2] 🚀 FastAPI Arka Plan Sunucusu Başlatılıyor (Port 8000)...")
backend_proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "backend.main:app", "--port", "8000"],
    cwd=os.path.dirname(os.path.abspath(__file__))
)

time.sleep(2)

# 2. Start Streamlit Frontend
print("\n[2/2] 🎨 Streamlit Kullanıcı Arayüzü Başlatılıyor (Port 8501)...")
print("👉 Tarayıcınız otomatik açılmazsa şu adrese gidin: http://localhost:8501")
print("👉 Kapatmak için bu pencerede CTRL + C tuşlarına basın.\n")

frontend_proc = subprocess.Popen(
    [sys.executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501"],
    cwd=os.path.dirname(os.path.abspath(__file__))
)

try:
    frontend_proc.wait()
except KeyboardInterrupt:
    print("\n\n🛑 İlaçAI kapatılıyor...")
finally:
    try:
        frontend_proc.terminate()
    except Exception:
        pass
    try:
        backend_proc.terminate()
    except Exception:
        pass
    print("✅ Tüm servisler güvenle durduruldu.")
