"""
app.py
──────
Streamlit chat UI for knowBVRITH — the BVRIT Hyderabad College FAQ Chatbot.

Run:  streamlit run app.py
"""

import hashlib
import json
import os
import time
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Paths & branding ──────────────────────────────────────────────────────────
ROOT = Path(__file__).parent
LOGO_PATH = ROOT / "static" / "images" / "bvrith_logo.png"
ASSISTANT_AVATAR = str(LOGO_PATH) if LOGO_PATH.exists() else "🎓"

QUICK_QUESTIONS = [
    "What B.Tech courses are offered?",
    "What is the admission process?",
    "What are the tuition fees?",
    "Tell me about placements",
    "What are the hostel facilities?",
    "How can I contact the college?",
]

# ── Page config (must be the FIRST Streamlit call) ────────────────────────────
st.set_page_config(
    page_title="knowBVRITH · BVRIT Hyderabad",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

from login import check_login  # noqa: E402
from observability import ObservabilityService
from observability.utils import count_tokens, hash_text, safe_summary
from rag_engine import RAGEngine  # noqa: E402

try:
    import psutil
except ImportError:
    psutil = None

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&display=swap');
 
html, body, [class*="css"] {
    font-family: 'Montserrat', sans-serif;
    background: radial-gradient(circle at top left, #F6FFF2 0%, #EFF7E9 45%, #F8FAF2 100%) !important;
}
 
#MainMenu, footer, .stDeployButton { visibility: hidden; }
header[data-testid="stHeader"] {
    background: rgba(250, 252, 247, 0.92);
    border-bottom: 1px solid #D8E4C8;
}
 
.block-container {
    padding-top: 1.8rem;
    max-width: 1150px;
}
 
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #F9FCF6 0%, #EAF3E7 100%);
    border-right: 1px solid #D8E4C8;
}
[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
 
.sidebar-brand {
    text-align: center;
    padding: 0.6rem 0 1rem;
    border-bottom: 1px solid #D8E4C8;
    margin-bottom: 1rem;
}
.sidebar-brand .brand-name {
    font-size: 1.15rem;
    font-weight: 700;
    color: #1E622F;
    margin: 0.4rem 0 0.15rem;
}
.sidebar-brand .brand-sub {
    font-size: 0.74rem;
    color: #4B6A53;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
 
.hero-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #F4F8EC 100%);
    border: 1px solid #D8E4C8;
    border-left: 5px solid #8BC34A;
    border-radius: 20px;
    padding: 1.5rem 1.75rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 10px 30px rgba(46, 94, 46, 0.08);
}
.hero-card h1 {
    font-size: 1.9rem;
    font-weight: 800;
    color: #1B5E20;
    margin: 0 0 0.45rem;
    line-height: 1.18;
}
.hero-card p {
    color: #42593E;
    font-size: 1rem;
    margin: 0;
    line-height: 1.7;
}
 
.overview-cards {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
    margin-bottom: 1.25rem;
}
.overview-card {
    background: #FFFFFF;
    border: 1px solid #DCE8D3;
    border-radius: 18px;
    padding: 1rem 1.2rem;
    box-shadow: 0 8px 22px rgba(95, 125, 81, 0.06);
}
.overview-card h4 {
    margin: 0 0 0.5rem;
    color: #2D5A26;
    font-size: 1rem;
    font-weight: 700;
}
.overview-card p {
    margin: 0;
    color: #52614B;
    font-size: 0.92rem;
    line-height: 1.5;
}
.overview-card span {
    display: inline-block;
    font-size: 0.78rem;
    color: #5A7748;
    margin-top: 0.75rem;
}
 
.feature-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #EEF7E7;
    color: #2F6236;
    border-radius: 999px;
    padding: 0.55rem 1rem;
    margin: 0.2rem 0.3rem 0 0;
    border: 1px solid #C5D9A8;
    font-size: 0.84rem;
    font-weight: 600;
}
 
.welcome-card {
    background: #FFFFFF;
    border: 1px solid #E0EBD0;
    border-radius: 18px;
    padding: 1.25rem 1.4rem;
    margin: 0.5rem 0 1.25rem;
    box-shadow: 0 6px 22px rgba(46, 94, 46, 0.06);
}
.welcome-card h3 {
    color: #1F612F;
    font-size: 1.15rem;
    margin: 0 0 0.75rem;
}
.welcome-card ul {
    margin: 0;
    padding-left: 1.1rem;
    color: #3D4F3A;
    font-size: 0.92rem;
    line-height: 1.75;
}
 
.quick-label {
    font-size: 0.78rem;
    font-weight: 700;
    color: #4F7942;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0.4rem 0 0.55rem;
}
 
div[data-testid="stHorizontalBlock"] .stButton > button {
    border: 1px solid #B8D6A4;
    background: linear-gradient(180deg, #FFFFFF 0%, #F4F7ED 100%);
    color: #2E5E33;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 600;
    padding: 0.5rem 0.9rem;
    transition: all 0.18s ease;
    white-space: nowrap;
}
div[data-testid="stHorizontalBlock"] .stButton > button:hover {
    background: #E8F5D6;
    border-color: #8BC34A;
    color: #1B5E20;
    transform: translateY(-1px);
}
 
.source-box {
    background: #F1F8E9;
    border-left: 4px solid #689F38;
    border-radius: 10px;
    padding: 0.9rem 1rem;
    font-size: 0.86rem;
    color: #37562E;
    margin-top: 0.85rem;
}
.routing-badge {
    display: inline-flex;
    align-items: center;
    background: #EEF3E4;
    color: #3F6D33;
    border: 1px solid #C5D9A8;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.3rem 0.85rem;
    margin-bottom: 0.7rem;
    letter-spacing: 0.03em;
}
.latency-tag {
    font-size: 0.72rem;
    color: #6F826E;
    margin-top: 0.55rem;
}
.badge-ok   { color: #2E7D32; font-weight: 700; }
.badge-warn { color: #E68A2E; font-weight: 700; }
 
div[data-testid="stChatInput"] textarea {
    border-radius: 22px !important;
    border: 1.5px solid #BFD7A4 !important;
    padding: 1rem !important;
}
div[data-testid="stChatInput"] textarea:focus {
    border-color: #689F38 !important;
    box-shadow: 0 0 0 2px rgba(139, 195, 74, 0.18) !important;
}
 
div[data-testid="stChatMessage"] {
    border-radius: 22px !important;
    padding: 1rem !important;
    margin-bottom: 0.85rem !important;
    background: #FFFFFF !important;
    border: 1px solid rgba(140, 195, 74, 0.18) !important;
    box-shadow: 0 8px 24px rgba(48, 81, 35, 0.04) !important;
}
div[data-testid="stChatMessage"] span {
    color: #3A5A31 !important;
}
 
.sidebar-section {
    font-size: 0.78rem;
    font-weight: 700;
    color: #4F7942;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin: 0.75rem 0 0.35rem;
}
.sidebar-footer {
    font-size: 0.7rem;
    color: #7A8C6F;
    text-align: center;
    line-height: 1.5;
    margin-top: 1.3rem;
}

.hero-card {
    background: linear-gradient(135deg, #FFFFFF 0%, #F4F8EC 100%);
    border: 1px solid #D8E4C8;
    border-left: 5px solid #8BC34A;
    border-radius: 16px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 4px 18px rgba(46, 94, 46, 0.07);
}
.hero-card h1 {
    font-size: 1.55rem;
    font-weight: 700;
    color: #1B5E20;
    margin: 0 0 0.35rem;
    line-height: 1.25;
}
.hero-card p {
    color: #4A5D45;
    font-size: 0.92rem;
    margin: 0;
    line-height: 1.55;
}

.welcome-card {
    background: #FFFFFF;
    border: 1px solid #E0EBD0;
    border-radius: 14px;
    padding: 1.1rem 1.25rem;
    margin: 0.5rem 0 1rem;
    box-shadow: 0 2px 10px rgba(46, 94, 46, 0.05);
}
.welcome-card h3 {
    color: #2E5E2E;
    font-size: 1rem;
    margin: 0 0 0.65rem;
}
.welcome-card ul {
    margin: 0;
    padding-left: 1.1rem;
    color: #3D4F3A;
    font-size: 0.88rem;
    line-height: 1.65;
}

.quick-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: #5A6B52;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin: 0.2rem 0 0.55rem;
}

div[data-testid="stHorizontalBlock"] .stButton > button {
    border: 1px solid #C5D9A8;
    background: #FFFFFF;
    color: #2E5E2E;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 500;
    padding: 0.35rem 0.75rem;
    transition: all 0.15s ease;
    white-space: nowrap;
}
div[data-testid="stHorizontalBlock"] .stButton > button:hover {
    background: #E8F5D6;
    border-color: #8BC34A;
    color: #1B5E20;
}

.source-box {
    background: #F1F8E9;
    border-left: 4px solid #689F38;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 0.82rem;
    color: #33691E;
    margin-top: 8px;
}
.routing-badge {
    display: inline-block;
    background: #EEF3E4;
    color: #4F7942;
    border: 1px solid #C5D9A8;
    border-radius: 999px;
    font-size: 0.68rem;
    font-weight: 600;
    padding: 2px 10px;
    margin-bottom: 6px;
    letter-spacing: 0.03em;
}
.latency-tag {
    font-size: 0.72rem;
    color: #8A9A82;
    margin-top: 6px;
}
.overview-card-row {
    display: flex;
    flex-wrap: wrap;
    gap: 1rem;
    margin-bottom: 1rem;
}
.overview-card {
    flex: 1 1 190px;
    background: #ffffff;
    border: 1px solid #dee8d5;
    border-radius: 18px;
    padding: 1rem 1rem 0.8rem;
    box-shadow: 0 14px 30px rgba(76, 114, 72, 0.08);
}
.overview-card-title {
    color: #5C7A43;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.55rem;
}
.overview-card-value {
    font-size: 1.7rem;
    font-weight: 800;
    color: #234421;
    margin-bottom: 0.45rem;
}
.overview-card-note {
    color: #6B7F61;
    font-size: 0.82rem;
    line-height: 1.5;
}
.badge-ok   { color: #2E7D32; font-weight: 600; }
.badge-warn { color: #E68A2E; font-weight: 600; }

[data-testid="stChatInput"] textarea {
    border-radius: 14px !important;
    border: 1.5px solid #C5D9A8 !important;
}
[data-testid="stChatInput"] textarea:focus {
    border-color: #689F38 !important;
    box-shadow: 0 0 0 2px rgba(139, 195, 74, 0.2) !important;
}

.sidebar-section {
    font-size: 0.78rem;
    font-weight: 700;
    color: #4F7942;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin: 0.6rem 0 0.35rem;
}
.sidebar-footer {
    font-size: 0.68rem;
    color: #8A9A82;
    text-align: center;
    line-height: 1.5;
    margin-top: 1rem;
}
</style>
""", unsafe_allow_html=True)

# ── Session-state initialisation ──────────────────────────────────────────────
def _init_state():
    defaults = {
        "messages":         [],
        "chat_history":     [],
        "engine":           None,
        "engine_status":    None,
        "init_error":       None,
        "section_filter":   "All Sections",
        "pending_question": None,
        "session_id":       None,
        "user_id":          None,
        "request_timestamps": [],
        "query_cache":      {},
        "conversation_summary": "",
        "feedback_submitted": {},
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()

if os.getenv("ENABLE_LOGIN", "false").lower() in ("1", "true", "yes"):
    if not check_login():
        st.stop()


def _render_sidebar_brand():
    st.markdown('<div class="sidebar-brand">', unsafe_allow_html=True)
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), use_container_width=True)
    st.markdown(
        '<p class="brand-name">knowBVRITH</p>'
        '<p class="brand-sub">College Information Assistant</p>'
        '</div>',
        unsafe_allow_html=True,
    )


@st.cache_resource
def get_observability_service():
    return ObservabilityService()

service = get_observability_service()


def _render_hero():
    st.markdown(
        '<div class="hero-card">'
        '<h1>BVRIT Hyderabad College Assistant</h1>'
        '<p>Ask anything about admissions, departments, fees, placements, campus life, '
        'faculty, and services — supported by on-campus knowledge and observability insights.</p>'
        '</div>',
        unsafe_allow_html=True,
    )


def _render_overview_cards():
    metrics = service.metrics.get_live_metrics()
    avg_cost = metrics.get("avg_cost", 0.0)
    error_rate = metrics.get("error_rate", 0.0)
    success_rate = 100.0 - (error_rate * 100.0)
    status_text = "Healthy" if error_rate < 0.05 else "Attention Needed"
    st.markdown(
        '<div class="overview-card-row">'
        f'<div class="overview-card"><div class="overview-card-title">Queries</div>'
        f'<div class="overview-card-value">{metrics.get("query_count", 0)}</div>'
        '<div class="overview-card-note">Total chatbot requests</div></div>'
        f'<div class="overview-card"><div class="overview-card-title">Avg latency</div>'
        f'<div class="overview-card-value">{metrics.get("avg_latency_ms", 0.0):.0f} ms</div>'
        '<div class="overview-card-note">Response time across all queries</div></div>'
        f'<div class="overview-card"><div class="overview-card-title">Avg cost</div>'
        f'<div class="overview-card-value">${avg_cost:.3f}</div>'
        '<div class="overview-card-note">Estimated cost per query</div></div>'
        f'<div class="overview-card"><div class="overview-card-title">Success rate</div>'
        f'<div class="overview-card-value">{success_rate:.0f}%</div>'
        f'<div class="overview-card-note">System health: {status_text}</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )


def _render_quick_questions():
    st.markdown('<p class="quick-label">Quick questions</p>', unsafe_allow_html=True)
    cols = st.columns(3)
    for i, question in enumerate(QUICK_QUESTIONS):
        with cols[i % 3]:
            if st.button(question, key=f"quick_{i}", use_container_width=True):
                st.session_state.pending_question = question
                st.rerun()


def _initialize_session() -> str:
    if not st.session_state.session_id:
        user_id = st.session_state.get("login_username") or os.getenv("APP_USER_ID", "anonymous_user")
        if user_id == "anonymous_user":
            user_id = f"anonymous-{uuid.uuid4().hex[:8]}"
        st.session_state.user_id = user_id
        st.session_state.session_id = service.create_session(user_id)
    return st.session_state.session_id


def _record_memory_usage() -> None:
    if st.session_state.session_id and psutil:
        try:
            memory_mb = psutil.Process().memory_info().rss / (1024 * 1024)
            service.session_tracker.record_memory(st.session_state.session_id, round(memory_mb, 2))
        except Exception:
            pass


def _check_rate_limit() -> bool:
    now_ts = time.time()
    window = 60
    st.session_state.request_timestamps = [ts for ts in st.session_state.request_timestamps if now_ts - ts <= window]
    if len(st.session_state.request_timestamps) >= 15:
        return False
    st.session_state.request_timestamps.append(now_ts)
    return True


def _summarize_history(messages: list) -> str:
    text = " ".join(getattr(msg, "content", str(msg)) for msg in messages[-20:])
    return safe_summary(text, max_length=220)


def _routing_badge(routing: str) -> str:
    labels = {
        "rag": "Knowledge Base",
        "tool": "Calculator",
        "rag_or_conversation": "Conversation",
    }
    return labels.get(routing, routing.replace("_", " ").title())


# ── Engine factory ────────────────────────────────────────────────────────────
def _load_engine(chunk_size: int, chunk_overlap: int, top_k: int):
    engine = RAGEngine(chunk_size=chunk_size, chunk_overlap=chunk_overlap, top_k=top_k)
    status = engine.initialize()
    return engine, status


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    _render_sidebar_brand()

    with st.expander("Index Settings", expanded=False):
        chunk_size    = st.slider("Chunk Size",     500, 2000, 1000, 100)
        chunk_overlap = st.slider("Chunk Overlap",   50,  500,  200,  50)
        top_k         = st.slider("Top-K Retrieval",  1,   10,    5,   1)
        rebuild_btn   = st.button("Rebuild Index", use_container_width=True, type="primary")

    st.markdown('<p class="sidebar-section">Section Filter</p>', unsafe_allow_html=True)
    section_slot = st.empty()

    st.markdown('<p class="sidebar-section">System Status</p>', unsafe_allow_html=True)
    status_slot = st.empty()

    session_id = _initialize_session()
    metrics = service.metrics.get_live_metrics()
    st.markdown('<p class="sidebar-section">Live Observability</p>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Users", metrics.get("total_users", 0))
    m2.metric("Sessions", metrics.get("total_sessions", 0))
    m3.metric("Cost", f"${metrics.get('total_cost', 0.0):.2f}")
    m4.metric("P95 Latency", f"{metrics.get('p95_latency_ms', 0.0):.0f} ms")

    session_stats = service.session_tracker.get_session_stats(session_id) or {}
    query_count = session_stats.get('query_count', 0) or 0
    avg_latency_ms = round((session_stats.get('total_latency_ms', 0.0) / query_count), 1) if query_count else 0.0
    st.markdown('<p class="sidebar-section">Session Stats</p>', unsafe_allow_html=True)
    st.markdown(f"**Queries:** {query_count}  ")
    st.markdown(f"**Avg latency:** {avg_latency_ms} ms  ")
    st.markdown(f"**Total tokens:** {session_stats.get('total_tokens', 0)}  ")
    st.markdown(f"**Session cost:** ${session_stats.get('session_cost', 0) / 100:.2f}  ")
    st.markdown(f"**Model:** {session_stats.get('primary_model', 'unknown')}  ")
    st.markdown(f"**Memory usage:** {session_stats.get('memory_usage_mb', 'N/A')} MB  ")

    st.markdown("---")
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chat_history = []
        st.session_state.pending_question = None
        st.rerun()

    st.markdown(
        '<p class="sidebar-footer">knowBVRITH · BVRIT Hyderabad<br>'
        'LangChain · ChromaDB · GPT-4o Mini</p>',
        unsafe_allow_html=True,
    )


# ── Engine bootstrap ──────────────────────────────────────────────────────────
spinner_slot = st.empty()

try:
    if rebuild_btn:
        st.session_state.engine = None
        st.session_state.engine_status = None

    if st.session_state.engine is None:
        with spinner_slot:
            with st.spinner("Initialising knowledge base… (first run may take ~30 s)"):
                engine, status = _load_engine(chunk_size, chunk_overlap, top_k)
        st.session_state.engine = engine
        st.session_state.engine_status = status
        st.session_state.init_error = None
        spinner_slot.empty()

    engine: RAGEngine = st.session_state.engine
    status = st.session_state.engine_status

    with status_slot.container():
        st.markdown(f"**Document:** `{status.get('document', 'N/A')}`")
        st.markdown(f"**Chunks:** `{status.get('chunk_count', '?')}`")
        idx = status.get("index_status", "Unknown")
        cls = "badge-ok" if idx.lower() in ("newly built", "loaded from disk") else "badge-warn"
        st.markdown(f"**Index:** <span class='{cls}'>{idx}</span>", unsafe_allow_html=True)

    with section_slot.container():
        sel = st.selectbox("Filter by section:", engine.get_sections(), index=0, label_visibility="collapsed")
        st.session_state.section_filter = sel

except Exception as exc:
    st.session_state.init_error = str(exc)
    spinner_slot.empty()


# ── Error gate ────────────────────────────────────────────────────────────────
if st.session_state.init_error:
    st.error(f"Initialisation Error: {st.session_state.init_error}")
    st.info(
        "Make sure:\n"
        "1. Your knowledge-base `.docx` file is in the project folder.\n"
        "2. `OPENROUTER_API_KEY` is set in `.env`.\n"
        "3. All dependencies are installed: `pip install -r requirements.txt`"
    )
    st.stop()

# ── Page header ───────────────────────────────────────────────────────────────
if LOGO_PATH.exists():
    header_left, header_right = st.columns([1.1, 2.4], vertical_alignment="center")
    with header_left:
        st.image(str(LOGO_PATH), use_container_width=True)
    with header_right:
        _render_hero()
        _render_overview_cards()
else:
    _render_hero()
    _render_overview_cards()

# ── Chat history ──────────────────────────────────────────────────────────────
if not st.session_state.messages:
    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        st.markdown(
            '<div class="welcome-card">'
            '<h3>Welcome to knowBVRITH</h3>'
            '<p>Hello! I\'m your smart guide to '
            '<strong>BVRIT Hyderabad College of Engineering for Women</strong>. '
            'I can help you with:</p>'
            '<ul>'
            '<li><strong>About BVRIT</strong> — history, vision, accreditations</li>'
            '<li><strong>Departments</strong> — CSE, ECE, EEE, IT, AI&ML, Data Science & more</li>'
            '<li><strong>Admissions</strong> — eligibility, process, key dates, documents</li>'
            '<li><strong>Fee Structure</strong> — tuition, hostel, scholarships</li>'
            '<li><strong>Placements</strong> — stats, top recruiters, training</li>'
            '<li><strong>Campus & Facilities</strong> — labs, library, sports, hostel</li>'
            '<li><strong>Faculty</strong> — strength, HODs, research output</li>'
            '<li><strong>Contact</strong> — phone, email, directions</li>'
            '</ul></div>',
            unsafe_allow_html=True,
        )
    _render_quick_questions()

for msg in st.session_state.messages:
    avatar = "👤" if msg["role"] == "user" else ASSISTANT_AVATAR
    with st.chat_message(msg["role"], avatar=avatar):
        if msg["role"] == "assistant" and msg.get("routing"):
            st.markdown(
                f'<span class="routing-badge">{_routing_badge(msg["routing"])}</span>',
                unsafe_allow_html=True,
            )
        st.markdown(msg["content"])
        for img_path in msg.get("images", []):
            if Path(img_path).exists():
                st.image(img_path, use_container_width=True)
        if msg.get("sources"):
            st.markdown(
                f'<div class="source-box"><strong>Sources</strong><br>{msg["sources"]}</div>',
                unsafe_allow_html=True,
            )
        if msg.get("latency"):
            st.markdown(
                f'<div class="latency-tag">Response time: {msg["latency"]} s</div>',
                unsafe_allow_html=True,
            )

# ── Chat input ────────────────────────────────────────────────────────────────
user_input = st.chat_input("Ask about admissions, fees, departments, placements…")

if not user_input and st.session_state.pending_question:
    user_input = st.session_state.pending_question
    st.session_state.pending_question = None

if user_input:
    user_input = user_input.strip()
    if not user_input:
        st.stop()

    if len(user_input) > 2000:
        user_input = user_input[:2000] + "…"

    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)

    cache_key = hash_text(user_input + "|" + "".join(getattr(msg, "content", "") for msg in st.session_state.chat_history[-6:]))
    cached_result = st.session_state.query_cache.get(cache_key)

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        ans_slot = st.empty()
        img_slot = st.empty()
        src_slot = st.empty()
        latency_slot = st.empty()
        feedback_slot = st.empty()

        if cached_result:
            result = cached_result
            result["cached"] = True
            routing = result.get("routing", "cache")
            answer = result["answer"]
            sources = result.get("sources", "")
            img_paths = result.get("img_paths", [])
            latency = result.get("latency", 0.0)
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
                "latency": latency,
                "images": img_paths,
                "routing": routing,
            })
            st.session_state.db_query_count = st.session_state.get("db_query_count", 0) + 1
            ans_slot.markdown(
                f'<span class="routing-badge">Cached response</span>\n\n{answer}',
                unsafe_allow_html=True,
            )
            if img_paths:
                with img_slot.container():
                    for img_path in img_paths:
                        st.image(img_path, use_container_width=True)
            if sources:
                src_slot.markdown(
                    f'<div class="source-box"><strong>Sources</strong><br>{sources}</div>',
                    unsafe_allow_html=True,
                )
            latency_slot.markdown(
                f'<div class="latency-tag">Response time: {latency} s</div>',
                unsafe_allow_html=True,
            )
        else:
            if not _check_rate_limit():
                ans_slot.error("Rate limit exceeded. Please wait a moment before asking again.")
                st.session_state.messages.append({"role": "assistant", "content": "Rate limit exceeded. Please wait a moment before asking again."})
                st.stop()

            active_experiment = service.db.get_active_experiment()
            prompt_variant = None
            prompt_version = "default_v1"
            if active_experiment:
                prompt_variant = service.ab_test.select_variant(active_experiment["id"])
                engine.set_prompt_variant(prompt_variant)
                prompt_version = f"{active_experiment['name']}:{prompt_variant}"
            else:
                active_prompt = service.ab_test.get_active_prompt_version("assistant")
                if active_prompt:
                    prompt_version = active_prompt["version_name"]

            llm_call = service.logger.create_call(
                session_id=st.session_state.session_id,
                user_id=st.session_state.user_id,
                conversation_id=st.session_state.session_id,
                model_name=engine.llm.model,
            )
            llm_call.user_message_hash = hash_text(user_input)
            llm_call.user_message_summary = safe_summary(user_input, max_length=120)
            llm_call.record_context(
                prompt_version=prompt_version,
                embedding_model=getattr(engine.embeddings, "model", None),
                ab_test_variant=prompt_variant,
            )

            with llm_call:
                try:
                    result = engine.query_with_tools(
                        question=user_input,
                        chat_history=st.session_state.chat_history,
                        section_filter=st.session_state.get("section_filter", "All Sections"),
                        verbose=False,
                    )
                except Exception as exc:
                    raise

            answer = result.get("answer", "")
            docs = result.get("source_documents", [])
            latency = result.get("latency", 0.0)
            routing = result.get("routing", "rag")
            sources = engine.format_sources(docs)
            img_paths = engine.extract_images_from_docs(docs)

            tool_calls = result.get("tool_calls", [])
            if tool_calls:
                llm_call.tool_used = ",".join([t.get("tool", "tool") for t in tool_calls])
            llm_call.record_context(
                tool_used=llm_call.tool_used or routing,
                retrieved_chunk_count=len(docs),
            )
            llm_call.record_tokens(
                count_tokens(user_input, engine.llm.model),
                count_tokens(answer, engine.llm.model),
            )
            service.session_tracker.set_primary_model(st.session_state.session_id, engine.llm.model)
            st.session_state.query_cache[cache_key] = {
                "answer": answer,
                "sources": sources,
                "img_paths": img_paths,
                "latency": latency,
                "routing": routing,
            }

            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": sources,
                "latency": latency,
                "images": img_paths,
                "routing": routing,
            })

            ans_slot.markdown(
                f'<span class="routing-badge">{_routing_badge(routing)}</span>\n\n{answer}',
                unsafe_allow_html=True,
            )
            if img_paths:
                with img_slot.container():
                    for img_path in img_paths:
                        st.image(img_path, use_container_width=True)
            src_slot.markdown(
                f'<div class="source-box"><strong>Sources</strong><br>{sources}</div>',
                unsafe_allow_html=True,
            )
            latency_slot.markdown(
                f'<div class="latency-tag">Response time: {latency} s</div>',
                unsafe_allow_html=True,
            )

            alert_metrics = {
                "latency_ms": latency * 1000.0,
                "cost_per_query": llm_call.estimate_cost_cents() / 100.0,
            }
            alerts = service.alert_engine.evaluate(alert_metrics, st.session_state.session_id, llm_call.id)
            for alert in alerts:
                st.warning(f"Alert: {alert['message']}")

        if len(st.session_state.chat_history) > 40:
            st.session_state.chat_history = st.session_state.chat_history[-40:]

        if st.session_state.messages and len(st.session_state.chat_history) > 0:
            st.session_state.conversation_summary = _summarize_history(st.session_state.chat_history)

        feedback_id = cache_key
        with feedback_slot.expander("Help us improve this answer", expanded=False):
            with st.form(key=f"feedback_form_{feedback_id}"):
                rating = st.radio("Answer rating", [1, 2, 3, 4, 5], index=4, horizontal=True)
                helpful = st.radio("Was this helpful?", ["Yes", "No"], index=0)
                feedback_text = st.text_area("Comments", placeholder="Optional feedback")
                submitted = st.form_submit_button("Submit feedback")
                if submitted:
                    latest_log_id = None
                    if cached_result:
                        latest_log_id = None
                    else:
                        latest_log_id = llm_call.id
                    if latest_log_id:
                        service.db.add_feedback(latest_log_id, rating, helpful == "Yes", feedback_text or None)
                        st.success("Thank you for your feedback.")
