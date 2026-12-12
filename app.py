import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from core.pipeline import process_request

DB_PATH = Path(__file__).parent / "database" / "intentguard.db"
TABLES = ("customers", "products", "orders")
SHIELD = "M60 8 L104 24 V58 C104 84 84 104 60 114 C36 104 16 84 16 58 V24 Z"
SUGGESTIONS = [
    "Show me products with low stock",
    "Which customers have unpaid orders?",
    "What are my best sellers?",
]

st.set_page_config(page_title="INTENTGUARD", page_icon="🛡️", layout="wide")

CSS = """
<style>
.stApp { background: linear-gradient(180deg, #FFFFFF 0%, #EFF6FF 100%); }

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1D4ED8 0%, #172554 100%);
}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] code { color: #FFFFFF; }
[data-testid="stSidebar"] [data-testid="stMetric"] {
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.3);
    box-shadow: 0 6px 0 rgba(0,0,0,0.18);
}
[data-testid="stSidebar"] [data-testid="stMetricLabel"] *,
[data-testid="stSidebar"] [data-testid="stMetricValue"] { color: #FFFFFF; }
.side-logo { text-align: center; margin-bottom: 12px; }
.side-name { color: #FFFFFF; font-weight: 800; letter-spacing: 3px; margin-top: 4px; }
.pill { display: inline-block; padding: 6px 14px; border-radius: 999px;
        font-weight: 600; font-size: 0.85rem; margin: 8px 0; }
.pill.ok { background: #FFFFFF; color: #1E3A8A; }
.pill.bad { background: #0B1B3A; color: #FFFFFF; }

/* Slim header */
.topbar {
    display: flex; align-items: center; gap: 14px;
    padding: 10px 18px; margin-bottom: 18px;
    background: linear-gradient(135deg, #FFFFFF, #DBEAFE);
    border-radius: 20px;
    box-shadow: 0 6px 0 -2px #BFDBFE, 0 18px 28px -12px rgba(29,78,216,0.35);
}
.top-title {
    font-size: 1.6rem; font-weight: 900; letter-spacing: 3px; line-height: 1.1;
    background: linear-gradient(180deg, #3B82F6, #1E3A8A);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.top-sub { color: #3B4F7A; font-size: 0.9rem; }

/* Buttons */
.stButton > button {
    background: linear-gradient(180deg, #3B82F6, #1D4ED8);
    color: #FFFFFF; border: none; border-radius: 14px;
    padding: 10px 20px; font-weight: 700;
    box-shadow: 0 5px 0 #1E3A8A, 0 12px 18px rgba(30,58,138,0.3);
    transition: all 0.1s ease;
}
.stButton > button:hover { transform: translateY(-2px); color: #FFFFFF; }
.stButton > button:active {
    transform: translateY(4px);
    box-shadow: 0 1px 0 #1E3A8A, 0 4px 8px rgba(30,58,138,0.35);
}

/* Chat bubbles: assistant on the left, user on the right */
[data-testid="stChatMessage"] {
    background: #FFFFFF; border: 1px solid #DBEAFE;
    border-radius: 18px; padding: 14px 18px; margin: 0 12% 14px 0;
    box-shadow: 0 6px 16px rgba(29,78,216,0.10);
}
[data-testid="stChatMessage"]:has(.user-marker) {
    flex-direction: row-reverse; text-align: right;
    margin: 0 0 14px 25%;
    background: linear-gradient(180deg, #3B82F6, #1D4ED8); border: none;
}
[data-testid="stChatMessage"]:has(.user-marker) * { color: #FFFFFF; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def logo_svg(size=110, uid="a"):
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">'
        "<defs>"
        f'<linearGradient id="sh{uid}" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#60A5FA"/>'
        '<stop offset="55%" stop-color="#1D4ED8"/>'
        '<stop offset="100%" stop-color="#172554"/>'
        "</linearGradient>"
        f'<filter id="dr{uid}" x="-20%" y="-20%" width="140%" height="150%">'
        '<feDropShadow dx="0" dy="8" stdDeviation="6" flood-color="#172554" flood-opacity="0.45"/>'
        "</filter>"
        "</defs>"
        f'<path d="{SHIELD}" fill="url(#sh{uid})" filter="url(#dr{uid})"/>'
        '<path d="M60 8 L16 24 V58 C16 84 36 104 60 114 Z" fill="#FFFFFF" fill-opacity="0.14"/>'
        f'<path d="{SHIELD}" fill="none" stroke="#FFFFFF" stroke-opacity="0.6" stroke-width="2.5"/>'
        '<path d="M40 60 L54 74 L82 44" fill="none" stroke="#FFFFFF" stroke-width="10" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>"
    )


def get_count(table):
    if table not in TABLES:
        raise ValueError("Unknown table")
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    conn.close()
    return count


def show_outcome(outcome):
    status = outcome["status"]
    if status == "allow":
        st.write(outcome["message"])
        table = pd.DataFrame(outcome["rows"], columns=outcome["columns"])
        st.dataframe(table, width="stretch")
    elif status == "block":
        st.error(outcome["message"])
    elif status == "clarify":
        st.warning(outcome["message"])
    else:
        st.info(outcome["message"])


def render_user(text):
    with st.chat_message("user"):
        st.markdown('<span class="user-marker"></span>', unsafe_allow_html=True)
        st.write(text)


def render_message(msg):
    if msg["role"] == "user":
        render_user(msg["content"])
    else:
        with st.chat_message("assistant", avatar="🛡️"):
            show_outcome(msg["outcome"])


def set_pending(text):
    st.session_state.pending = text


def new_chat():
    st.session_state.messages = []


if "messages" not in st.session_state:
    st.session_state.messages = []

db_connected = DB_PATH.exists()

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown(
        f'<div class="side-logo">{logo_svg(70, "s")}'
        '<div class="side-name">INTENTGUARD</div></div>',
        unsafe_allow_html=True,
    )
    st.button("＋ New chat", on_click=new_chat)
    if db_connected:
        st.markdown('<div class="pill ok">● Database connected</div>', unsafe_allow_html=True)
        st.metric("Customers", get_count("customers"))
        st.metric("Products", get_count("products"))
        st.metric("Orders", get_count("orders"))
    else:
        st.markdown('<div class="pill bad">● Database not found</div>', unsafe_allow_html=True)
        st.write("Run: python database/seed.py")

# ---------- Header ----------
st.markdown(
    f'<div class="topbar">{logo_svg(48, "m")}<div>'
    '<div class="top-title">INTENTGUARD</div>'
    '<div class="top-sub">Understand your business. Verify before you act.</div>'
    "</div></div>",
    unsafe_allow_html=True,
)

# ---------- Chat ----------
typed = st.chat_input("Ask about your business...")
pending = st.session_state.pop("pending", None)
text = (typed or pending or "").strip()

for msg in st.session_state.messages:
    render_message(msg)

if not st.session_state.messages and not text:
    with st.chat_message("assistant", avatar="🛡️"):
        st.write(
            "Hi! I'm INTENTGUARD. Ask me about your stock, orders, sales or "
            "customers in plain language. I only read data, and I check every "
            "request before I act."
        )
    cols = st.columns(len(SUGGESTIONS))
    for col, suggestion in zip(cols, SUGGESTIONS):
        col.button(suggestion, on_click=set_pending, args=(suggestion,))

if text:
    render_user(text)
    with st.chat_message("assistant", avatar="🛡️"):
        with st.spinner("INTENTGUARD is checking your request..."):
            outcome = process_request(text)
        show_outcome(outcome)
    st.session_state.messages.append({"role": "user", "content": text})
    st.session_state.messages.append({"role": "assistant", "outcome": outcome})