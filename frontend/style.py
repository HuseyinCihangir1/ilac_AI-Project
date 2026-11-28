SENIOR_APP_CSS = """
<style>
    /* Mobile App Container Framework */
    .block-container {
        max-width: 520px !important;
        padding-top: 1.5rem !important;
        padding-bottom: 3rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        margin: 0 auto !important;
    }

    /* Base Typography & High Contrast */
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        color: #0f172a !important;
        font-size: 19px !important;
    }

    /* Header styling */
    h1 {
        font-size: 2.2rem !important;
        font-weight: 800 !important;
        color: #1e3a8a !important;
        margin-bottom: 0.2rem !important;
        text-align: center;
    }

    h2, h3 {
        font-size: 1.5rem !important;
        font-weight: 700 !important;
        color: #1e293b !important;
    }

    /* Subtitle banner */
    .app-subtitle {
        text-align: center;
        font-size: 1.15rem;
        color: #475569;
        margin-bottom: 1.2rem;
        font-weight: 500;
    }

    /* Senior-Friendly Tab Design */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #e2e8f0;
        padding: 6px;
        border-radius: 14px;
        margin-bottom: 1.2rem;
    }

    .stTabs [data-baseweb="tab"] {
        height: 52px;
        font-size: 1.05rem !important;
        font-weight: 700 !important;
        border-radius: 10px;
        color: #1e293b;
        background-color: transparent;
        padding: 0 16px;
    }

    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #1d4ed8 !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    }

    /* Medication Dose Cards */
    .dose-card-pending {
        background-color: #ffffff;
        border: 2.5px solid #cbd5e1;
        border-left: 8px solid #3b82f6;
        border-radius: 16px;
        padding: 18px 20px;
        margin-bottom: 16px;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
    }

    .dose-card-taken {
        background-color: #f0fdf4;
        border: 2.5px solid #86efac;
        border-left: 8px solid #22c55e;
        border-radius: 16px;
        padding: 18px 20px;
        margin-bottom: 16px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.03);
    }

    .dose-time {
        font-size: 1.5rem;
        font-weight: 800;
        color: #1e3a8a;
    }

    .dose-name {
        font-size: 1.45rem;
        font-weight: 800;
        color: #0f172a;
        margin-top: 4px;
    }

    .dose-badge-tok {
        display: inline-block;
        background-color: #fef3c7;
        color: #92400e;
        font-weight: 700;
        font-size: 0.95rem;
        padding: 4px 12px;
        border-radius: 20px;
        border: 1px solid #fde68a;
        margin-top: 6px;
    }

    .dose-badge-ac {
        display: inline-block;
        background-color: #ffedd5;
        color: #9a3412;
        font-weight: 700;
        font-size: 0.95rem;
        padding: 4px 12px;
        border-radius: 20px;
        border: 1px solid #fed7aa;
        margin-top: 6px;
    }

    .dose-badge-farketmez {
        display: inline-block;
        background-color: #e0f2fe;
        color: #0369a1;
        font-weight: 700;
        font-size: 0.95rem;
        padding: 4px 12px;
        border-radius: 20px;
        border: 1px solid #bae6fd;
        margin-top: 6px;
    }

    /* Big Accessible Button Overrides */
    div.stButton > button {
        width: 100% !important;
        min-height: 54px !important;
        font-size: 1.25rem !important;
        font-weight: 800 !important;
        border-radius: 14px !important;
        cursor: pointer !important;
        transition: all 0.15s ease-in-out;
        border: none !important;
    }

    div.stButton > button:hover {
        transform: scale(1.015);
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }

    /* "İlacımı Aldım" custom green button styling */
    .btn-take button {
        background-color: #16a34a !important;
        color: #ffffff !important;
        box-shadow: 0 4px 10px rgba(22, 163, 74, 0.35) !important;
    }

    .btn-take button:hover {
        background-color: #15803d !important;
    }

    /* Primary Blue Action Button */
    .btn-primary button {
        background-color: #2563eb !important;
        color: #ffffff !important;
    }

    /* Soft Undo Button */
    .btn-undo button {
        background-color: #f1f5f9 !important;
        color: #64748b !important;
        border: 1px solid #cbd5e1 !important;
        min-height: 42px !important;
        font-size: 1rem !important;
    }

    /* Form Inputs */
    .stTextInput input, .stSelectbox div[data-baseweb="select"] {
        font-size: 1.15rem !important;
        min-height: 50px !important;
        border-radius: 10px !important;
    }

    /* Chat bubble */
    .assistant-card {
        background-color: #f8fafc;
        border: 2px solid #93c5fd;
        border-radius: 16px;
        padding: 16px 20px;
        margin-top: 12px;
        font-size: 1.15rem;
        line-height: 1.6;
    }

    /* Health status badge */
    .status-pill {
        display: inline-block;
        font-size: 0.9rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 12px;
        margin: 2px 4px;
    }
    .status-online { background-color: #dcfce7; color: #166534; }
    .status-offline { background-color: #fee2e2; color: #991b1b; }
</style>
"""
