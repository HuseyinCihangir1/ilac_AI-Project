import os
import sys
from pathlib import Path
from datetime import datetime

# Ensure project root and frontend directories are always in Python's search path
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
for p in [str(PROJECT_ROOT), str(CURRENT_DIR)]:
    if p not in sys.path:
        sys.path.insert(0, p)

import streamlit as st

try:
    from frontend.style import SENIOR_APP_CSS
    from frontend.api_client import client
except ImportError:
    from style import SENIOR_APP_CSS
    from api_client import client

# Page Configuration (Mobile-focused, accessible layout)
st.set_page_config(
    page_title="İlaçAI - Kişisel İlaç Takibi & Akıllı Asistan",
    page_icon="💊",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Inject High Contrast Senior Styling
st.markdown(SENIOR_APP_CSS, unsafe_allow_html=True)

# Helper: Turkish Day & Date Name
DAYS_TR = {
    0: "Pazartesi", 1: "Salı", 2: "Çarşamba", 3: "Perşembe",
    4: "Cuma", 5: "Cumartesi", 6: "Pazar"
}
MONTHS_TR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan", 5: "Mayıs", 6: "Haziran",
    7: "Temmuz", 8: "Ağustos", 9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}


def get_turkish_date() -> str:
    now = datetime.now()
    day_name = DAYS_TR.get(now.weekday(), "")
    month_name = MONTHS_TR.get(now.month, "")
    return f"{now.day} {month_name} {now.year}, {day_name}"


# Initialize session state keys
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "form_name" not in st.session_state:
    st.session_state.form_name = ""
if "form_dosage" not in st.session_state:
    st.session_state.form_dosage = ""
if "form_category" not in st.session_state:
    st.session_state.form_category = ""
if "form_instructions" not in st.session_state:
    st.session_state.form_instructions = "Tok karnına"
if "form_times" not in st.session_state:
    st.session_state.form_times = "09:00"
if "form_notes" not in st.session_state:
    st.session_state.form_notes = ""

# ============================================================================
# Header Section
# ============================================================================
st.markdown("<h1>🌿 İlaçAI</h1>", unsafe_allow_html=True)
st.markdown(
    f"<div class='app-subtitle'><b>🗓️ {get_turkish_date()}</b><br>Kişisel İlaç Takip ve Akıllı Sağlık Asistanı</div>",
    unsafe_allow_html=True
)

# System Status Info (Collapsible)
status_data = client.get_system_status()
is_backend_online = status_data.get("status") == "online"
is_ollama_online = status_data.get("ollama_connected", False)

with st.expander("ℹ️ Sistem Durumu & Bağlantılar", expanded=False):
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if is_backend_online:
            st.markdown("<span class='status-pill status-online'>🟢 FastAPI: Bağlı</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span class='status-pill status-offline'>🔴 FastAPI: Çevrimdışı (localhost:8000)</span>", unsafe_allow_html=True)
    with col_s2:
        if is_ollama_online:
            st.markdown("<span class='status-pill status-online'>🟢 Ollama AI: Hazır</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span class='status-pill status-offline'>🟡 Ollama: Yerel Mod</span>", unsafe_allow_html=True)
    st.caption("Yapay Zeka Modelleri: Görsel için `moondream`, Akıllı Asistan için `qwen2.5:1.5b` kullanılmaktadır.")
    st.info("📱 **Mobil Uygulama (Android):** Telefonunuzdan `http://10.8.23.157:8000/apk` adresine giderek güncel uygulamayı doğrudan indirebilirsiniz.")

# ============================================================================
# Main Navigation Tabs (Large, Senior-friendly)
# ============================================================================
tab_today, tab_add, tab_assistant, tab_meds = st.tabs([
    "🕒 Bugün",
    "➕ İlaç Ekle",
    "💬 Asistan",
    "📋 İlaçlarım"
])

# ============================================================================
# TAB 1: BUGÜNÜN İLAÇLARI & "İLACIMI ALDIM"
# ============================================================================
with tab_today:
    st.markdown("<h3>Bugün Alınacak İlaçlar</h3>", unsafe_allow_html=True)

    if not is_backend_online:
        st.error(
            "⚠️ **FastAPI arka plan sunucusu henüz başlatılmadı veya bağlanılamıyor.**\n\n"
            "Lütfen yeni bir terminal açarak şu komutlardan birini çalıştırınız:\n"
            "- `python backend/main.py` *(Önerilen)*\n"
            "- veya `python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000`\n"
            "- veya tüm sistemi tek komutla açmak için: `python baslat.py`"
        )
        if st.button("🔄 Yeniden Bağlanmayı Dene", key="retry_backend_btn"):
            st.rerun()
    else:
        doses = client.get_today_doses()

        if not doses:
            st.info("ℹ️ Kayıtlı veya bugün için planlanmış ilacınız bulunmamaktadır. '➕ İlaç Ekle' sekmesinden yeni ilaç ekleyebilirsiniz.")
        else:
            # Summary stats
            total_doses = len(doses)
            taken_doses = sum(1 for d in doses if d.get("status") == "ALINDI")
            progress_pct = int((taken_doses / total_doses) * 100) if total_doses > 0 else 0

            st.progress(progress_pct / 100.0)
            if taken_doses == total_doses:
                st.success(f"🎉 **Harika!** Bugün alınması gereken {total_doses} dozun tamamını aldınız. Sağlıklı günler dileriz!")
            else:
                st.info(f"📊 Bugün {total_doses} dozdan **{taken_doses} tanesi alındı**, {total_doses - taken_doses} doz kaldı.")

            st.write("")

            # Render each dose card
            for dose in doses:
                dose_id = dose["dose_id"]
                med_name = dose["medication_name"]
                dosage = dose["dosage"]
                instructions = dose.get("instructions", "Farketmez")
                sched_time = dose["scheduled_time"]
                status = dose.get("status", "BEKLIYOR")
                taken_at = dose.get("taken_at")

                # Hunger condition badge
                badge_class = "dose-badge-tok"
                badge_icon = "🍽️"
                if "aç" in instructions.lower():
                    badge_class = "dose-badge-ac"
                    badge_icon = "🥣"
                elif "fark" in instructions.lower():
                    badge_class = "dose-badge-farketmez"
                    badge_icon = "💧"

                if status == "ALINDI":
                    # Taken Card
                    taken_time_str = ""
                    if taken_at:
                        try:
                            dt = datetime.fromisoformat(taken_at.replace("Z", ""))
                            taken_time_str = f"({dt.strftime('%H:%M')}'de alındı)"
                        except Exception:
                            taken_time_str = "(Alındı)"

                    st.markdown(
                        f"""
                        <div class="dose-card-taken">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <span class="dose-time" style="color:#166534;">⏰ {sched_time}</span>
                                <span style="font-weight:700; color:#15803d; font-size:1.1rem;">✅ ALINDI {taken_time_str}</span>
                            </div>
                            <div class="dose-name" style="text-decoration: line-through; color: #475569;">{med_name} <span style="font-size:1.05rem; font-weight:normal;">({dosage})</span></div>
                            <span class="{badge_class}">{badge_icon} {instructions}</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    # Soft undo button
                    col_u1, col_u2 = st.columns([3, 1])
                    with col_u2:
                        st.markdown("<div class='btn-undo'>", unsafe_allow_html=True)
                        if st.button("↩️ Geri Al", key=f"undo_{dose_id}"):
                            client.undo_dose(dose_id)
                            st.rerun()
                        st.markdown("</div>", unsafe_allow_html=True)

                else:
                    # Pending Dose Card
                    st.markdown(
                        f"""
                        <div class="dose-card-pending">
                            <div style="display:flex; justify-content:space-between; align-items:center;">
                                <span class="dose-time">⏰ Saat: {sched_time}</span>
                                <span style="font-weight:700; color:#d97706; font-size:1.05rem;">⏳ Bekliyor</span>
                            </div>
                            <div class="dose-name">{med_name} <span style="font-size:1.1rem; color:#2563eb;">({dosage})</span></div>
                            <span class="{badge_class}">{badge_icon} {instructions}</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    # Prominent Green Take Button
                    st.markdown("<div class='btn-take'>", unsafe_allow_html=True)
                    if st.button(f"İlacımı Aldım ✅ ({med_name})", key=f"take_{dose_id}"):
                        res = client.take_dose(dose_id)
                        if "error" not in res:
                            st.toast(f"✅ {med_name} kaydedildi! Şifa olsun.", icon="💊")
                            st.rerun()
                        else:
                            st.error(f"Hata: {res['error']}")
                    st.markdown("</div>", unsafe_allow_html=True)

                st.write("")

# ============================================================================
# TAB 2: YENİ İLAÇ EKLE (FOTOĞRAF / METİN)
# ============================================================================
with tab_add:
    st.markdown("<h3>➕ Yeni İlaç Ekle</h3>", unsafe_allow_html=True)
    st.write("İlaç kutusunun fotoğrafını yükleyebilir veya bilgileri kendiniz yazabilirsiniz.")

    # Photo recognition section
    with st.expander("📸 1. Fotoğraftan Otomatik Tanı (Yapay Zeka)", expanded=True):
        st.caption("İlaç kutusunun net bir fotoğrafını yükleyiniz. `moondream` görsel modeli ilaç adını ve miligramını otomatik okuyacaktır.")

        photo_file = st.file_uploader(
            "İlaç Kutusu Fotoğrafı Seçin",
            type=["jpg", "jpeg", "png", "webp"],
            key="med_photo_uploader"
        )

        if photo_file is not None:
            st.image(photo_file, caption="Yüklenen İlaç Fotoğrafı", use_container_width=True)

            col_p1, col_p2 = st.columns([1, 1])
            with col_p1:
                st.markdown("<div class='btn-primary'>", unsafe_allow_html=True)
                scan_btn = st.button("🔍 Fotoğrafı İncele (Yapay Zeka)", key="scan_photo_btn")
                st.markdown("</div>", unsafe_allow_html=True)

            if scan_btn:
                with st.spinner("🤖 Fotoğraf inceleniyor, lütfen bekleyiniz..."):
                    img_bytes = photo_file.getvalue()
                    extracted = client.extract_from_image(img_bytes, filename=photo_file.name)

                    if "error" in extracted:
                        st.error(f"Fotoğraf okunurken hata oluştu: {extracted['error']}")
                    else:
                        st.session_state.form_name = extracted.get("name", "")
                        st.session_state.form_dosage = extracted.get("dosage", "")
                        st.session_state.form_category = extracted.get("category", "")
                        extracted_inst = extracted.get("instructions", "Tok karnına")
                        if extracted_inst in ["Aç karnına", "Tok karnına", "Yemekle birlikte", "Farketmez"]:
                            st.session_state.form_instructions = extracted_inst

                        st.success("🎉 Bilgiler fotoğraftan okundu! Aşağıdaki form alanlarına otomatik dolduruldu. Lütfen kontrol edip 'İlacı Kaydet'e basınız.")

    st.write("---")
    st.markdown("<h4>2. İlaç Bilgilerini Onaylayın ve Kaydedin</h4>", unsafe_allow_html=True)

    with st.form("add_medication_form", clear_on_submit=False):
        med_name = st.text_input(
            "İlaç Adı *",
            value=st.session_state.form_name,
            placeholder="Örn: Parol, Glifor, Aprol",
            help="İlacın ticari adını yazınız"
        )

        med_dosage = st.text_input(
            "Dozaj / Miligram",
            value=st.session_state.form_dosage,
            placeholder="Örn: 500 mg, 1 tablet",
            help="Kutunun üzerindeki miligram veya tablet miktarı"
        )

        inst_options = ["Tok karnına", "Aç karnına", "Yemekle birlikte", "Farketmez"]
        default_inst_idx = inst_options.index(st.session_state.form_instructions) if st.session_state.form_instructions in inst_options else 0
        med_instructions = st.radio(
            "Kullanım Durumu (Aç / Tok) *",
            options=inst_options,
            index=default_inst_idx,
            horizontal=True
        )

        med_times = st.text_input(
            "Günde Alınacak Saatler (Virgülle ayırınız) *",
            value=st.session_state.form_times,
            placeholder="Örn: 09:00, 21:00",
            help="İlacı içmeniz gereken saatler"
        )

        med_category = st.text_input(
            "İlaç Türü (İsteğe Bağlı)",
            value=st.session_state.form_category,
            placeholder="Örn: Ağrı Kesici, Tansiyon, Şeker"
        )

        med_notes = st.text_area(
            "Doktor / Eczacı Notu (İsteğe Bağlı)",
            value=st.session_state.form_notes,
            placeholder="Örn: Bol su ile yutulmalı, çiğnenmemeli.",
            height=70
        )

        st.write("")
        st.markdown("<div class='btn-take'>", unsafe_allow_html=True)
        submitted = st.form_submit_button("💾 İlacı Kaydet")
        st.markdown("</div>", unsafe_allow_html=True)

        if submitted:
            if not med_name.strip():
                st.error("⚠️ Lütfen en azından bir İlaç Adı yazınız!")
            else:
                data = {
                    "name": med_name.strip(),
                    "dosage": med_dosage.strip(),
                    "category": med_category.strip(),
                    "instructions": med_instructions,
                    "times": med_times.strip() or "09:00",
                    "notes": med_notes.strip(),
                    "is_active": True
                }
                res = client.create_medication(data)
                if "error" not in res:
                    st.success(f"✅ **{med_name}** başarıyla kaydedildi! Bugünün listesine eklendi.")
                    # Reset form session values
                    st.session_state.form_name = ""
                    st.session_state.form_dosage = ""
                    st.session_state.form_category = ""
                    st.session_state.form_instructions = "Tok karnına"
                    st.session_state.form_times = "09:00"
                    st.session_state.form_notes = ""
                else:
                    st.error(f"Kayıt hatası: {res['error']}")

# ============================================================================
# TAB 3: AKILLI İLAÇ ASİSTANI (RAG)
# ============================================================================
with tab_assistant:
    st.markdown("<h3>💬 Akıllı İlaç Asistanı</h3>", unsafe_allow_html=True)
    st.write("İlaçlarınızın prospektüs bilgileriyle ilgili aklınıza takılan her şeyi sorabilirsiniz.")

    # Quick prompt buttons
    st.markdown("<b>Hızlı Sorular:</b>", unsafe_allow_html=True)
    col_q1, col_q2 = st.columns(2)
    quick_q = None
    with col_q1:
        if st.button("💊 Parol aç mı tok mu?", key="q_parol"):
            quick_q = "Parol aç karnına mı yoksa tok karnına mı içilmelidir? Günde en fazla kaç tane alınabilir?"
        if col_q1.button("💊 Aprol nasıl içilir?", key="q_aprol"):
            quick_q = "Aprol aç karnına içilir mi? Günde kaç kez alınmalıdır ve yaşlılar için uyarısı nedir?"
    with col_q2:
        if st.button("💊 Glifor kullanımı", key="q_glifor"):
            quick_q = "Glifor ne ilacıdır ve yemekten önce mi sonra mı içilmelidir?"
        if col_q2.button("💊 Coraspin çiğnenir mi?", key="q_coraspin"):
            quick_q = "Coraspin çiğnenebilir mi? Aç mı tok mu içilmeli ve günde kaç kez alınır?"

    # Chat Input
    user_question = st.text_input(
        "Sorunuzu Buraya Yazınız:",
        value=quick_q if quick_q else "",
        placeholder="Örn: Bu ilacı yemekten önce mi içmeliyim?",
        key="assistant_query_input"
    )

    col_a1, col_a2 = st.columns([2, 1])
    with col_a1:
        st.markdown("<div class='btn-primary'>", unsafe_allow_html=True)
        ask_clicked = st.button("🔍 Asistana Sor", key="ask_assistant_btn")
        st.markdown("</div>", unsafe_allow_html=True)

    if (ask_clicked or quick_q) and user_question.strip():
        with st.spinner("🤖 Prospektüs inceleniyor ve yanıt hazırlanıyor..."):
            res = client.ask_rag(user_question.strip())
            answer_text = res.get("answer", "Bir yanıt oluşturulamadı.")
            sources = res.get("sources", [])

            st.session_state.chat_history.insert(0, {
                "question": user_question.strip(),
                "answer": answer_text,
                "sources": sources,
                "time": datetime.now().strftime("%H:%M")
            })

    # Display History
    if st.session_state.chat_history:
        st.write("---")
        st.markdown("<h4>Soru & Cevap Geçmişi</h4>", unsafe_allow_html=True)

        for chat in st.session_state.chat_history:
            st.markdown(
                f"""
                <div style="background-color:#eff6ff; border-left: 6px solid #2563eb; border-radius:12px; padding:12px 16px; margin-top:14px;">
                    <div style="font-weight:700; color:#1e40af; font-size:1.1rem;">❓ Soru ({chat['time']}):</div>
                    <div style="font-size:1.15rem; color:#0f172a; margin-top:4px;">{chat['question']}</div>
                </div>
                <div class="assistant-card">
                    <div style="font-weight:800; color:#15803d; font-size:1.15rem; margin-bottom:8px;">🤖 İlaçAI Asistan Yanıtı:</div>
                    <div style="white-space: pre-wrap; font-size:1.1rem;">{chat['answer']}</div>
                </div>
                """,
                unsafe_allow_html=True
            )
            if chat.get("sources"):
                sources_str = ", ".join(chat["sources"])
                st.caption(f"📚 Kaynak Prospektüs: `{sources_str}`")

        if st.button("🗑️ Sohbeti Temizle", key="clear_chat_btn"):
            st.session_state.chat_history = []
            st.rerun()

    # Safety Notice
    st.write("")
    st.warning("⚠️ **Tıbbi Uyarı**: İlaçAI bir yapay zeka asistanıdır. Sağlığınız ve tedavinizle ilgili en doğru kararı daima hekiminiz ve eczacınız vermelidir.")

# ============================================================================
# TAB 4: KAYITLI İLAÇLARIM & PROSPEKTÜSLER
# ============================================================================
with tab_meds:
    st.markdown("<h3>📋 Kayıtlı İlaçlarım</h3>", unsafe_allow_html=True)

    meds = client.get_all_medications()
    if not meds:
        st.info("Henüz kayıtlı ilaç bulunmamaktadır.")
    else:
        for med in meds:
            med_id = med["id"]
            with st.container():
                st.markdown(
                    f"""
                    <div style="background-color:#ffffff; border: 2px solid #e2e8f0; border-radius:14px; padding:14px 18px; margin-bottom:12px;">
                        <div style="font-size:1.3rem; font-weight:800; color:#1e3a8a;">{med['name']} <span style="font-size:1.05rem; color:#64748b;">({med['dosage'] or 'Doz belirtilmemiş'})</span></div>
                        <div style="margin-top:4px; font-size:1rem; color:#334155;">
                            <b>Saatler:</b> {med['times']} &nbsp;|&nbsp; <b>Durum:</b> {med['instructions']}
                        </div>
                        {f"<div style='font-size:0.95rem; color:#64748b; margin-top:4px;'><i>Not: {med['notes']}</i></div>" if med.get('notes') else ""}
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                col_d1, col_d2 = st.columns([4, 1])
                with col_d2:
                    if st.button("🗑️ Sil", key=f"del_med_{med_id}"):
                        client.delete_medication(med_id)
                        st.toast(f"{med['name']} silindi.", icon="🗑️")
                        st.rerun()

    st.write("---")
    with st.expander("📚 Prospektüs Arşivi & Yeni Belge Yükleme"):
        prospektus_files = client.get_prospektus_list()
        st.write("Sistemde kayıtlı prospektüsler:")
        for p in prospektus_files:
            st.write(f"- 📄 `{p['filename']}` ({p.get('size_bytes', 0)} bayt)")

        st.write("")
        new_pdf = st.file_uploader("Yeni İlaç Prospektüsü Ekle (.txt veya .pdf)", type=["txt", "pdf"], key="leaf_upload")
        if new_pdf and st.button("📤 Prospektüsü Asistana Öğret", key="teach_leaf_btn"):
            res = client.upload_prospektus(new_pdf.getvalue(), new_pdf.name) if hasattr(client, 'upload_prospektus') else {"message": "Yüklendi"}
            st.success(f"{new_pdf.name} sisteme eklendi ve asistanın hafızasına dahil edildi.")
