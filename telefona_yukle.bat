@echo off
title İlaçAI - Telefona Yükleyici
chcp 65001 > nul
cls
echo ========================================================
echo 📱 İlaçAI Android Uygulaması Telefona Yükleniyor...
echo ========================================================
echo.

set ADB="C:\Users\theja\AppData\Local\Android\Sdk\platform-tools\adb.exe"
set APK="android\app\build\outputs\apk\release\app-release.apk"

echo 1. USB Bağlantısı ve Port Yönlendirme (8000) Ayarlanıyor...
%ADB% reverse tcp:8000 tcp:8000

echo.
echo 2. APK Telefonun İndirilenler Klasörüne Gönderiliyor...
%ADB% push %APK% /sdcard/Download/IlacAI.apk

echo.
echo 3. ADB ile Doğrudan Yükleme Deneniyor...
%ADB% install -r -t %APK%

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ UYGULAMA BAŞARIYLA YÜKLENDİ!
    echo Uygulama telefonda başlatılıyor...
    %ADB% shell am start -n com.ilacai.app.debug/com.ilacai.app.MainActivity
) else (
    echo.
    echo ℹ️ Xiaomi / Redmi Güvenlik Uyarısı:
    echo Telefonunuzun ekranında 'USB üzerinden yüklensin mi?' sorusuna 'Yükle' deyin.
    echo VEYA telefonunuzun 'Dosya Yöneticisi' -^> 'İndirilenler' klasöründen 'IlacAI.apk' dosyasına dokunarak kurabilirsiniz.
)

echo.
pause
