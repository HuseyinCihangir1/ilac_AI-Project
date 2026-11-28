import subprocess
import sys
import time
import os
import signal

print("=" * 60)
print("💊 İlaçAI - Kişisel İlaç Takip ve Akıllı Asistan Başlatılıyor...")
print("=" * 60)

root_dir = os.path.dirname(os.path.abspath(__file__))
sub_env = os.environ.copy()
sub_env["PYTHONPATH"] = root_dir + os.pathsep + sub_env.get("PYTHONPATH", "")

# 1. Start FastAPI Backend (Listening on 0.0.0.0 so phone on same Wi-Fi can connect)
print("\n[1/2] 🚀 FastAPI Arka Plan Sunucusu Başlatılıyor (0.0.0.0:8000)...")
backend_proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"],
    cwd=root_dir,
    env=sub_env
)

# Optional: If phone is connected via USB, forward port 8000 automatically
try:
    adb_path = r"C:\Users\theja\AppData\Local\Android\Sdk\platform-tools\adb.exe"
    if os.path.exists(adb_path):
        subprocess.run([adb_path, "reverse", "tcp:8000", "tcp:8000"], capture_output=True, check=False)
except Exception:
    pass

time.sleep(2)

# 2. Start Streamlit Frontend
print("\n[2/2] 🎨 Streamlit Kullanıcı Arayüzü Başlatılıyor (Port 8501)...")
print("👉 Tarayıcınız otomatik açılmazsa şu adrese gidin: http://localhost:8501")
print("📱 Mobil Uygulama Wi-Fi API Adresi: http://10.8.23.157:8000")
print("🔌 Mobil Uygulama USB API Adresi:  http://127.0.0.1:8000")
print("👉 Kapatmak için bu pencerede CTRL + C tuşlarına basın.\n")

frontend_proc = subprocess.Popen(
    [sys.executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port", "8501"],
    cwd=root_dir,
    env=sub_env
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
