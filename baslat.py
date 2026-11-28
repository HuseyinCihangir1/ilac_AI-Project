import subprocess
import sys
import time
import os
import signal
import socket

def get_wifi_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "192.168.1.39"

wifi_ip = get_wifi_ip()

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

time.sleep(2)

# 2. Start Streamlit Frontend
print("\n[2/2] 🎨 Streamlit Kullanıcı Arayüzü Başlatılıyor (Port 8501)...")
print("👉 Bilgisayar Tarayıcısı:            http://localhost:8501")
print(f"📶 Mobil Uygulama Wi-Fi API Adresi:  http://{wifi_ip}:8000")
print(f"📲 Telefondan Doğrudan APK İndirme: http://{wifi_ip}:8000/apk")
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
