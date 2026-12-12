import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from core.pipeline import process_request

DB_PATH = Path(__file__).parent / "database" / "intentguard.db"
TABLES = ("customers", "products", "orders")
SHIELD = "M60 8 L104 24 V58 C104 84 84 104 60 114 C36 104 16 84 16 58 V24 Z"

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

/* Hero card */
.hero {
    display: flex; align-items: center; gap: 24px;
    background: linear-gradient(135deg, #FFFFFF, #DBEAFE);
    border-radius: 28px; padding: 24px 32px; margin-bottom: 24px;
    transform: perspective(1000px) rotateX(2deg);
    box-shadow: 0 1px 0 #FFFFFF inset, 0 8px 0 -2px #BFDBFE,
                0 28px 40px -12px rgba(29,78,216,0.4);
}
.hero-title {
    font-size: 3rem; font-weight: 900; letter-spacing: 4px; line-height: 1.1;
    background: linear-gradient(180deg, #3B82F6, #1E3A8A);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.hero-sub { color: #3B4F7A; font-size: 1.1rem; margin-top: 6px; }

/* Input */
.stTextInput input {
    border: 2px solid #BFDBFE; border-radius: 14px; padding: 12px;
    box-shadow: inset 0 3px 6px rgba(30,58,138,0.08);
}
.stTextInput input:focus { border-color: #1D4ED8; }

/* 3D button */
.stButton > button {
    background: linear-gradient(180deg, #3B82F6, #1D4ED8);
    color: #FFFFFF; border: none; border-radius: 14px;
    padding: 10px 28px; font-weight: 700; letter-spacing: 1px;
    box-shadow: 0 6px 0 #1E3A8A, 0 14px 22px rgba(30,58,138,0.35);
    transition: all 0.1s ease;
}
.stButton > button:hover { transform: translateY(-2px); color: #FFFFFF; }
.stButton > button:active {
    transform: translateY(5px);
    box-shadow: 0 1px 0 #1E3A8A, 0 4px 8px rgba(30,58,138,0.35);
}

/* Chat bubbles */
[data-testid="stChatMessage"] {
    background: #FFFFFF; border-left: 6px solid #1D4ED8;
    border-radius: 16px; margin-bottom: 10px;
    box-shadow: 0 8px 18px rgba(29,78,216,0.15);
}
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


db_connected = DB_PATH.exists()

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown(
        f'<div class="side-logo">{logo_svg(70, "s")}'
        '<div class="side-name">INTENTGUARD</div></div>',
        unsafe_allow_html=True,
    )
    if db_connected:
        st.markdown('<div class="pill ok">● Database connected</div>', unsafe_allow_html=True)
        st.metric("Customers", get_count("customers"))
        st.metric("Products", get_count("products"))
        st.metric("Orders", get_count("orders"))
    else:
        st.markdown('<div class="pill bad">● Database not found</div>', unsafe_allow_html=True)
        st.write("Run: python database/seed.py")

# ---------- Main page ----------
st.markdown(
    f'<div class="hero">{logo_svg(120, "m")}<div>'
    '<div class="hero-title">INTENTGUARD</div>'
    '<div class="hero-sub">Understand your business. Verify before you act.</div>'
    "</div></div>",
    unsafe_allow_html=True,
)

if "history" not in st.session_state:
    st.session_state.history = []

request = st.text_input("What would you like to know about your business?")

if st.button("Analyze Request"):
    if not request.strip():
        st.warning("Please enter a request.")
    else:
        with st.spinner("INTENTGUARD is checking your request..."):
            outcome = process_request(request.strip())
        st.session_state.history.append((request.strip(), outcome))

st.divider()
st.subheader("Conversation")

if st.session_state.history:
    for question, outcome in reversed(st.session_state.history):
        st.chat_message("user").write(question)
        with st.chat_message("assistant"):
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
else:
    st.info("No requests yet. Try: Show me products with low stock.")