# 💊 DozAI (İlaçAI) - Yaşlı Dostu Kişisel İlaç Takip ve Akıllı Sağlık Asistanı (MVP)

**DozAI**, özellikle **60 yaş ve üzeri kıymetli büyüklerimizin** tek başlarına rahatlıkla kullanabilmeleri için tasarlanmış; mobil uygulama görünümünde, yüksek kontrastlı, büyük butonlu, **FastAPI** mimarisi üzerinde çalışan ve tamamen **yerel Ollama yapay zeka modelleriyle (`moondream` & `qwen2.5:1.5b`)** güçlendirilmiş bir İlaç Takip ve Akıllı İlaç Asistanı (RAG) projesidir.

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
   - Proje dizininde `dozai.db` dosyası otomatik olarak oluşturulur.
   - İlaçlar, günlük kullanım saatleri ve günlük alınan/bekleyen doz kayıtları SQLite üzerinde tutulur.
4. **Yerel Görsel Yapay Zeka (Ollama `moondream`):**
   - İlaç kutusunun fotoğrafı yüklendiğinde `moondream` modeli kutu üzerindeki ilaç adını, miligramını ve kullanım bilgilerini okur ve kayıt formuna otomatik doldurur.
5. **Akıllı İlaç Asistanı (Prospektüs RAG + Ollama `qwen2.5:1.5b`):**
   - `prospektusler/` klasöründeki resmi ilaç prospektüsleri (Parol, Aprol, Glifor, Coraspin vb.) vektörel/metin tabanlı olarak taranır.
   - Kullanıcı *"Bu ilaç aç mı tok mu içilir?"*, *"Günde kaç kez alabilirim?"* gibi sorular sorduğunda `qwen2.5:1.5b` modeli yaşlıların anlayabileceği nazik ve net bir Türkçe ile yanıt verir.

---

## 📁 Proje Klasör Yapısı

```
ilac_AI/
├── backend/                  # FastAPI REST API ve İş Mantığı
│   ├── config.py             # Veritabanı ve Ollama ayarları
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
├── database/                 # Veritabanı dizini (dozai.db)
├── prospektusler/            # Örnek ilaç prospektüsleri (.txt / .pdf)
│   ├── parol.txt             # Parol 500 mg kullanım bilgisi
│   ├── aprol.txt             # Aprol 550 mg (Naproksen) kullanım bilgisi
│   ├── glifor.txt            # Glifor 1000 mg (Metformin) kullanım bilgisi
│   └── coraspin.txt          # Coraspin 100 mg kullanım bilgisi
├── tests/                    # Otomatik uçtan uca sistem testleri
│   └── test_dozai.py         # API, veritabanı, RAG testleri
├── requirements.txt          # Gerekli Python kütüphaneleri
└── README.md                 # Proje tanıtım ve çalıştırma rehberi
```

---

## 🚀 Kurulum ve Adım Adım Çalıştırma Rehberi

### Adım 1: Gereksinimleri Yükleyin
Proje kök dizininde bir terminal açın ve gerekli kütüphaneleri kurun:
```bash
pip install -r requirements.txt
```

### Adım 2: Ollama Modellerini Hazırlayın
Bilgisayarınızda [Ollama](https://ollama.com)'nın kurulu ve çalışır durumda olduğundan emin olun:
```bash
# Görsel ilaç kutusu tanıma modeli:
ollama pull moondream

# Türkçe akıllı asistan modeli:
ollama pull qwen2.5:1.5b
```

---

### Adım 3: FastAPI Backend Sunucusunu Başlatın
Ayrı bir terminal penceresinde aşağıdaki komutu çalıştırarak REST API sunucusunu ayağa kaldırın:
```bash
uvicorn backend.main:app --reload --port 8000
```
- API başarıyla çalıştığında: `http://localhost:8000`
- İnteraktif Swagger Dokümantasyonu: `http://localhost:8000/docs` adresinde görüntülenebilir.

---

### Adım 4: Streamlit Frontend Arayüzünü Başlatın
İkinci bir terminal penceresinde aşağıdaki komutu çalıştırarak kullanıcı arayüzünü açın:
```bash
streamlit run frontend/app.py
```
- Tarayıcınızda otomatik olarak açılacaktır: `http://localhost:8501`

---

## 📱 Kullanım Kılavuzu

1. **🕒 Bugün Sekmesi:**
   - Bugün alınması gereken ilaçlar saat sırasına göre listelenir.
   - İlacınızı aldığınızda yeşil renkli **"İlacımı Aldım ✅"** butonuna basmanız yeterlidir. Alınan saat otomatik kaydedilir.
2. **➕ İlaç Ekle Sekmesi:**
   - **Fotoğraf ile:** İlaç kutusunun fotoğrafını yükleyin, *"Fotoğrafı İncele"* butonuna basın. `moondream` modeli bilgileri okuyarak forma doldurur.
   - **Elle Ekleme:** İlaç adını, saatini (örn: `09:00, 21:00`) ve Aç/Tok durumunu seçip *"İlacı Kaydet"* butonuna basarak kaydedin.
3. **💬 Asistan Sekmesi:**
   - İlaçlarınızla ilgili aklınıza takılan her şeyi sorabilirsiniz (*"Parol aç mı tok mu içilir?"*, *"Glifor nasıl kullanılır?"* vb.).
   - Asistan, `prospektusler/` arşivini tarayarak Türkçe, net ve güvenli bilgi sağlar.
4. **📋 İlaçlarım Sekmesi:**
   - Kayıtlı ilaçlarınızı görebilir, silebilir ve sisteme yeni ilaç prospektüsleri (.txt/.pdf) yükleyebilirsiniz.

---

## 🧪 Testlerin Çalıştırılması
Sistemin tüm bileşenlerini (FastAPI, SQLite, Doz Takibi, RAG motoru) test etmek için:
```bash
python tests/test_dozai.py
```

---

## 🛡️ Güvenlik ve Tıbbi Sorumluluk Reddi
*DozAI, kişisel ilaç takibinizi kolaylaştırmak ve prospektüs bilgilerine hızlı erişim sağlamak amacıyla geliştirilmiş bir yapay zeka asistanıdır. Asla hekim teşhisi veya tedavisi yerine geçmez. İlaç kullanımınızla ilgili tüm kararlarda daima doktorunuza ve eczacınıza danışınız.*
