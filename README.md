# 💊 İlaçAI - Yaşlı Dostu Kişisel İlaç Takip ve Akıllı Sağlık Asistanı (MVP)

**İlaçAI**, özellikle **60 yaş ve üzeri kıymetli büyüklerimizin** tek başlarına rahatlıkla kullanabilmeleri için tasarlanmış; mobil uygulama görünümünde, yüksek kontrastlı, büyük butonlu, **FastAPI** mimarisi üzerinde çalışan ve tamamen **yerel Ollama yapay zeka modelleriyle (`moondream` & `qwen2.5:1.5b`)** güçlendirilmiş bir İlaç Takip ve Akıllı İlaç Asistanı (RAG) projesidir.

---

## 🌟 Öne Çıkan Özellikler

1. **Yaşlı Dostu & Mobil Öncelikli Tasarım (60+ Yaş İçin):**
   - Karmaşadan uzak, ortalanmış akıllı telefon ekranı görünümü (390-500px).
   - Büyük puntolar (19-24px), net renk kontrastı ve okunması kolay kartlar.
   - Parmakla kolay dokunulabilir dev **"İlacımı Aldım ✅"** butonu.
2. **Mimari Ayrımı (Gelecekteki Android / Mobil Uygulama Entegrasyonu İçin):**
   - İş mantığı ve veritabanı doğrudan Streamlit içine gömülmemiştir.
   - **FastAPI** arkada bağımsız bir REST API olarak çalışır (ileride React Native / Flutter / Android Jetpack Compose doğrudan bu API'ye bağlanabilir).
   - **Streamlit**, FastAPI uç noktalarını tüketen hafif ve modern bir arayüzdür.
3. **Maliyetsiz ve Yerel SQLite Veritabanı:**
   - Proje dizininde `ilacai.db` dosyası otomatik olarak oluşturulur.
   - İlaçlar, günlük kullanım saatleri ve günlük alınan/bekleyen doz kayıtları SQLite üzerinde tutulur.
4. **Yerel Görsel Yapay Zeka (Ollama `moondream`):**
   - İlaç kutusunun fotoğrafı yüklendiğinde `moondream` modeli kutu üzerindeki ilaç adını, miligramını ve kullanım bilgilerini okur ve kayıt formuna otomatik doldurur.
5. **Akıllı İlaç Asistanı (Prospektüs RAG + Ollama `qwen2.5:1.5b`):**
   - `prospektusler/` klasöründeki resmi ilaç prospektüsleri (Parol, Aprol, Glifor, Coraspin vb.) taranır.
   - Kullanıcı *"Bu ilaç aç mı tok mu içilir?"*, *"Günde kaç kez alabilirim?"* gibi sorular sorduğunda `qwen2.5:1.5b` modeli yaşlıların anlayabileceği nazik ve net bir Türkçe ile yanıt verir.

---

## 📁 Proje Klasör Yapısı

```
ilac_AI/
├── baslat.py                 # ⭐ Tek komutla hem API'yi hem Arayüzü başlatan dosya
├── baslat.bat                # Windows için çift tıklamalı başlatıcı
├── backend/                  # FastAPI REST API ve İş Mantığı
│   ├── config.py             # Veritabanı (ilacai.db) ve Ollama ayarları
│   ├── database.py           # SQLite SQLAlchemy motoru ve oturum yönetimi
│   ├── models.py             # Medication ve DoseLog tabloları
│   ├── schemas.py            # Pydantic veri doğrulama şemaları
│   ├── main.py               # REST API uç noktaları (Endpoints)
│   └── services/
│       ├── ollama_service.py # moondream görsel ve qwen metin entegrasyonu
│       └── rag_service.py    # Prospektüs indeksleme ve akıllı arama
├── frontend/                 # Streamlit Yaşlı Dostu Arayüz
│   ├── app.py                # Streamlit ana ekranı (4 sekmeli mobil yapı)
│   ├── api_client.py         # FastAPI uç noktalarına istek atan istemci
│   └── style.py              # 60+ yaş için yüksek kontrastlı CSS stilleri
├── database/                 # Veritabanı dizini
├── prospektusler/            # Örnek ilaç prospektüsleri (.txt / .pdf)
│   ├── parol.txt             # Parol 500 mg kullanım bilgisi
│   ├── aprol.txt             # Aprol 550 mg (Naproksen) kullanım bilgisi
│   ├── glifor.txt            # Glifor 1000 mg (Metformin) kullanım bilgisi
│   └── coraspin.txt          # Coraspin 100 mg kullanım bilgisi
├── tests/                    # Otomatik uçtan uca sistem testleri
│   └── test_ilacai.py        # API, veritabanı, RAG testleri
├── requirements.txt          # Gerekli Python kütüphaneleri
└── README.md                 # Proje tanıtım ve çalıştırma rehberi
```

---

## 🚀 Çıktı Almak İçin Nasıl Çalıştırılır?

Projeyi çalıştırmanın **en kolay 2 yolu** vardır:

### 🌟 Yöntem 1 (Önerilen - Tek Komutla Çalıştırma):
Terminalde doğrudan şunu yazmanız yeterlidir:
```bash
python baslat.py
```
*(Windows'ta isterseniz doğrudan `baslat.bat` dosyasına çift tıklayabilirsiniz.)*

Bu komut:
1. Arka planda **FastAPI API** sunucusunu (`http://localhost:8000`) ayağa kaldırır.
2. Ardından **Streamlit Arayüzünü** (`http://localhost:8501`) açarak tarayıcınızda ekranı karşınıza getirir.

---

### Yöntem 2 (Ayrı Terminallerde Adım Adım Çalıştırma):

1. **Terminal 1 - FastAPI Backend:**
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```
2. **Terminal 2 - Streamlit Frontend:**
   ```bash
   streamlit run frontend/app.py
   ```
Tarayıcınızda `http://localhost:8501` adresine giderek uygulamayı kullanmaya başlayabilirsiniz!

---

## 🧪 Testlerin Çalıştırılması
Sistemin tüm fonksiyonlarını doğrulamak için:
```bash
python tests/test_ilacai.py
```
