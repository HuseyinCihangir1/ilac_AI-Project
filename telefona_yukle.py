import subprocess
import sys
import os

ADB = r"C:\Users\theja\AppData\Local\Android\Sdk\platform-tools\adb.exe"
APK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "android", "app", "build", "outputs", "apk", "release", "app-release.apk")

print("=" * 60)
print("📱 İlaçAI Android Uygulaması Telefona Yükleniyor...")
print("=" * 60)

# 1. Reverse port 8000
print("\n[1/3] 🔌 USB Port Yönlendirmesi Ayarlanıyor (8000)...")
subprocess.run([ADB, "reverse", "tcp:8000", "tcp:8000"], check=False)

# 2. Push APK to Download folder
print("\n[2/3] 📂 APK Dosyası Telefonun İndirilenler Klasörüne Gönderiliyor...")
res_push = subprocess.run([ADB, "push", APK, "/sdcard/Download/IlacAI.apk"], capture_output=True, text=True)
print(res_push.stdout.strip())

# 3. Install APK
print("\n[3/3] 📲 Telefona Kuruluyor...")
res_install = subprocess.run([ADB, "install", "-r", "-t", APK], capture_output=True, text=True)
print(res_install.stdout.strip())
if res_install.stderr:
    print(res_install.stderr.strip())

if "Success" in res_install.stdout:
    print("\n🎉 TEBRİKLER! İlaçAI uygulamanız başarıyla telefonunuza yüklendi!")
    print("🚀 Uygulama telefonda başlatılıyor...")
    subprocess.run([ADB, "shell", "am", "start", "-n", "com.ilacai.app.debug/com.ilacai.app.MainActivity"], check=False)
else:
    print("\nℹ️ Xiaomi/Redmi Güvenlik Notu:")
    print("1. Telefonunuzun ekranında 'USB üzerinden yüklensin mi?' uyarısı çıkarsa 'Yükle'ye basınız.")
    print("2. VEYA telefondan Dosya Yöneticisi -> İndirilenler -> 'IlacAI.apk' dosyasına dokunarak saniyeler içinde kurabilirsiniz!")
