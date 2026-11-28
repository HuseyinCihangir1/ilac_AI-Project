SENIOR_APP_CSS = """
<style>
    /* Mobile App Container Framework */
    .block-container {
        max-width: 500px !important;
        padding-top: 0.8rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 0.8rem !important;
        padding-right: 0.8rem !important;
        margin: 0 auto !important;
    }

    /* Base Typography & High Contrast */
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        color: #0f172a !important;
        font-size: 18px !important;
        background-color: #f8fafc !important;
    }

    /* Compact Medical Green Header (Dikeyde Küçültülmüş) */
    h1 {
        font-size: 1.5rem !important;
        font-weight: 900 !important;
        color: #15803d !important; /* Sağlık Yeşili */
        margin-top: 0 !important;
        margin-bottom: 0.15rem !important;
        text-align: center;
        letter-spacing: -0.3px;
    }

    h2, h3 {
        font-size: 1.35rem !important;
        font-weight: 800 !important;
        color: #15803d !important;
        margin-top: 0.4rem !important;
        margin-bottom: 0.4rem !important;
    }

    /* Subtitle banner */
    .app-subtitle {
        text-align: center;
        font-size: 0.95rem;
        color: #64748b; /* Gri tonu */
        margin-bottom: 0.8rem;
        font-weight: 500;
    }

    /* Senior-Friendly Medical Green Tab Design */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #e2e8f0; /* Gri zemin */
        padding: 4px;
        border-radius: 12px;
        margin-bottom: 0.8rem;
    }

    .stTabs [data-baseweb="tab"] {
        height: 46px;
        font-size: 1rem !important;
        font-weight: 700 !important;
        border-radius: 10px;
        color: #475569;
        background-color: transparent;
        padding: 0 12px;
        transition: none !important; /* Hızlı 0ms tepki */
    }

    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #15803d !important; /* Seçili yeşil */
        box-shadow: 0 2px 5px rgba(0,0,0,0.06);
    }

    /* Medication Dose Cards */
    .dose-card-pending {
        background-color: #ffffff;
        border: 2px solid #cbd5e1; /* Gri kenarlık */
        border-left: 8px solid #94a3b8; /* Gri bekleme vurgusu */
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
    }

    .dose-card-taken {
        background-color: #f0fdf4; /* Hafif açık yeşil */
        border: 2px solid #86efac;
        border-left: 8px solid #16a34a; /* Sağlık yeşili */
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 12px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.03);
    }

    .dose-time {
        font-size: 1.4rem;
        font-weight: 800;
        color: #15803d; /* Sağlık yeşili */
    }

    .dose-name {
        font-size: 1.35rem;
        font-weight: 800;
        color: #0f172a;
        margin-top: 2px;
    }

    .dose-badge-tok {
        display: inline-block;
        background-color: #fef3c7;
        color: #92400e;
        font-weight: 700;
        font-size: 0.9rem;
        padding: 3px 10px;
        border-radius: 12px;
        border: 1px solid #fde68a;
        margin-top: 4px;
    }

    .dose-badge-ac {
        display: inline-block;
        background-color: #ffedd5;
        color: #9a3412;
        font-weight: 700;
        font-size: 0.9rem;
        padding: 3px 10px;
        border-radius: 12px;
        border: 1px solid #fed7aa;
        margin-top: 4px;
    }

    .dose-badge-farketmez {
        display: inline-block;
        background-color: #f1f5f9;
        color: #334155;
        font-weight: 700;
        font-size: 0.9rem;
        padding: 3px 10px;
        border-radius: 12px;
        border: 1px solid #cbd5e1;
        margin-top: 4px;
    }

    /* Fast Accessible Button Overrides (0ms Hızlı Tepki) */
    div.stButton > button {
        width: 100% !important;
        min-height: 50px !important;
        font-size: 1.2rem !important;
        font-weight: 800 !important;
        border-radius: 12px !important;
        cursor: pointer !important;
        transition: transform 0.04s ease !important;
        border: none !important;
    }

    div.stButton > button:active {
        transform: scale(0.97) !important;
    }

    /* "İlacımı Aldım" custom green button styling */
    .btn-take button {
        background: linear-gradient(135deg, #16a34a, #15803d) !important;
        color: #ffffff !important;
        box-shadow: 0 3px 10px rgba(22, 163, 74, 0.35) !important;
    }

    .btn-take button:hover {
        background: #15803d !important;
    }

    /* Primary Medical Green Action Button */
    .btn-primary button {
        background: linear-gradient(135deg, #15803d, #16a34a) !important;
        color: #ffffff !important;
        box-shadow: 0 3px 10px rgba(21, 128, 61, 0.25) !important;
    }

    /* Soft Undo Button (Gri Tonu) */
    .btn-undo button {
        background-color: #f1f5f9 !important;
        color: #475569 !important;
        border: 1.5px solid #cbd5e1 !important;
        min-height: 40px !important;
        font-size: 0.95rem !important;
        font-weight: 700 !important;
    }

    /* Form Inputs */
    .stTextInput input, .stSelectbox div[data-baseweb="select"] {
        font-size: 1.1rem !important;
        min-height: 46px !important;
        border-radius: 10px !important;
        border: 2px solid #cbd5e1 !important;
    }

    /* Chat bubble */
    .assistant-card {
        background-color: #ffffff;
        border: 1.5px solid #cbd5e1;
        border-left: 6px solid #16a34a;
        border-radius: 14px;
        padding: 14px 16px;
        margin-top: 10px;
        font-size: 1.1rem;
        line-height: 1.5;
    }

    /* Health status badge */
    .status-pill {
        display: inline-block;
        font-size: 0.85rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 12px;
        margin: 2px 4px;
    }
    .status-online { background-color: #dcfce7; color: #166534; }
    .status-offline { background-color: #fee2e2; color: #991b1b; }
</style>
"""
