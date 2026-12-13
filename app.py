
import json
import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

from core.pipeline import process_request


# =========================================================
# 1. CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "database" / "intentguard.db"
AUDIT_PATH = BASE_DIR / "logs" / "audit.jsonl"

TABLES = ("customers", "products", "orders")

SUGGESTIONS = [
    "Show me products with low stock",
    "What are my best sellers?",
    "Show unpaid orders",
    "Show sales this month",
]

st.set_page_config(
    page_title="INTENTGUARD | AI Business Security",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# 2. THEME AND STYLING
# =========================================================

CSS = """
<style>

@import url(
    'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap'
);

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #F4F7FC;
    color: #17243B;
}

[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1450px;
    padding-top: 1.8rem;
    padding-bottom: 2.5rem;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background-color: #101D35 !important;
    border-right: 1px solid #263957;
}

[data-testid="stSidebar"] > div:first-child {
    background-color: #101D35 !important;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {
    color: #E7EEFA;
}

[data-testid="stSidebar"] [data-testid="stMetricLabel"] {
    color: #AFC3E0 !important;
}

[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] button {
    color: #FFFFFF !important;
    background-color: #1B3559 !important;
    border: 1px solid #42618A !important;
    border-radius: 10px !important;
}

[data-testid="stSidebar"] button:hover {
    background-color: #284A78 !important;
    border-color: #6EA7F5 !important;
}

[data-testid="stSidebar"] hr {
    border-color: #304766 !important;
}

/* BRAND */

.brand {
    padding: 12px 4px 25px 4px;
}

.brand-icon {
    font-size: 38px;
}

.brand-name {
    font-size: 23px;
    font-weight: 800;
    letter-spacing: 3px;
    color: #FFFFFF !important;
}

.brand-caption {
    font-size: 12px;
    margin-top: 6px;
    color: #AFC3E0 !important;
}

.section-label {
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 2px;
    color: #91A9CC !important;
    margin: 22px 0 10px 0;
}

/* SYSTEM STATUS */

.st-key-system_status_card {
    background-color: #1B3559 !important;
    border: 1px solid #42618A !important;
    border-radius: 10px !important;
    padding: 12px 14px !important;
    margin-top: 8px !important;
}

.st-key-system_status_card p {
    color: #FFFFFF !important;
    font-size: 13px !important;
}

.st-key-system_status_card [data-testid="stCaptionContainer"] p {
    color: #C5D5EA !important;
    font-size: 11px !important;
}

/* HERO */

.hero {
    background: linear-gradient(115deg, #142747, #24569C);
    border-radius: 20px;
    padding: 27px 30px;
    color: #FFFFFF;
    margin-bottom: 25px;
    box-shadow: 0 10px 30px rgba(22,54,103,.12);
}

.hero-title {
    font-size: 28px;
    font-weight: 800;
    color: #FFFFFF;
}

.hero-sub {
    color: #D0E0F6;
    font-size: 14px;
    margin-top: 7px;
}

.hero-tag {
    display: inline-block;
    background: rgba(255,255,255,.12);
    border: 1px solid rgba(255,255,255,.2);
    padding: 8px 13px;
    border-radius: 20px;
    font-size: 11px;
    margin-top: 16px;
    color: #FFFFFF;
}

/* KPI CARDS */

.kpi {
    background: #FFFFFF;
    border: 1px solid #E3EAF4;
    border-radius: 15px;
    padding: 18px 20px;
    min-height: 125px;
    box-shadow: 0 4px 14px rgba(30,55,90,.035);
}

.kpi-label {
    color: #71819A;
    font-size: 12px;
    font-weight: 700;
}

.kpi-value {
    color: #172D50;
    font-size: 30px;
    font-weight: 800;
    margin-top: 10px;
}

.kpi-note {
    color: #8493A8;
    font-size: 11px;
    margin-top: 3px;
}

/* BUTTONS */

.stButton > button {
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
    border: 1px solid #DCE6F4;
}

.stButton > button[kind="primary"] {
    background: #2459A6;
    border: 1px solid #2459A6;
    color: #FFFFFF;
}

.stButton > button[kind="primary"]:hover {
    background: #19477F;
    border-color: #19477F;
}

/* CHAT */

[data-testid="stChatMessage"] {
    border: 1px solid #DCE6F4;
    border-radius: 15px;
    background: #FFFFFF;
    padding: 16px;
    margin-bottom: 13px;
}

[data-testid="stChatMessageContent"] {
    color: #243650;
}

[data-testid="stChatInput"] {
    border-radius: 14px;
}

/* CHAT INTRO */

.chat-welcome {
    background: #FFFFFF;
    border: 1px solid #DFE8F5;
    border-radius: 18px;
    padding: 28px;
    margin: 15px 0 22px 0;
}

.chat-welcome h2 {
    color: #19365D;
    font-size: 25px;
    margin-bottom: 8px;
}

.chat-welcome p {
    color: #71819A;
    font-size: 14px;
}

/* CHAT LABEL */

.assistant-label {
    color: #2459A6;
    font-weight: 800;
    font-size: 12px;
    letter-spacing: 1px;
    margin-bottom: 7px;
}

/* TABS */

.stTabs [data-baseweb="tab-list"] {
    gap: 18px;
    border-bottom: 1px solid #E1E8F2;
}

.stTabs [data-baseweb="tab"] {
    font-weight: 700;
    color: #71819A;
}

.stTabs [aria-selected="true"] {
    color: #2459A6;
}

/* TABLES */

[data-testid="stDataFrame"] {
    border: 1px solid #E3EAF4;
    border-radius: 12px;
    overflow: hidden;
}

/* FOOTER */

footer {
    visibility: hidden;
}

@media (max-width: 768px) {
    .block-container {
        padding: 1rem;
    }

    .hero-title {
        font-size: 21px;
    }
}

</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


# =========================================================
# 3. SESSION STATE
# =========================================================

if "page" not in st.session_state:
    st.session_state.page = "dashboard"

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None


def open_conversation():
    st.session_state.page = "conversation"


def new_conversation():
    st.session_state.messages = []
    st.session_state.pending_prompt = None
    st.session_state.page = "conversation"


def open_dashboard():
    st.session_state.page = "dashboard"


def submit_suggestion(prompt):
    st.session_state.pending_prompt = prompt
    st.session_state.page = "conversation"


# =========================================================
# 4. DATABASE FUNCTIONS
# =========================================================

def get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError("Database file not found.")

    uri = DB_PATH.resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def get_count(table):
    if table not in TABLES:
        return 0

    try:
        with get_connection() as conn:
            return conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

    except Exception as error:
        print(f"[DATABASE COUNT ERROR] {error}")
        return 0


def get_table_data(table):
    if table not in TABLES:
        return pd.DataFrame()

    try:
        with get_connection() as conn:
            return pd.read_sql_query(
                f"SELECT * FROM {table} LIMIT 100",
                conn,
            )

    except Exception as error:
        print(f"[DATABASE TABLE ERROR] {error}")
        return pd.DataFrame()


def database_connected():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        return True

    except Exception:
        return False


# =========================================================
# 5. AUDIT FUNCTIONS
# =========================================================

def load_audit_events():
    events = []

    if not AUDIT_PATH.exists():
        return events

    try:
        with open(AUDIT_PATH, "r", encoding="utf-8") as file:
            for line in file:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    except OSError:
        return []

    return events[-200:]


# =========================================================
# 6. SYSTEM DATA
# =========================================================

db_ok = database_connected()

customers = get_count("customers")
products = get_count("products")
orders = get_count("orders")

audit_events = load_audit_events()

security_events = [
    event for event in audit_events
    if event.get("event_type") == "security_decision"
]

execution_events = [
    event for event in audit_events
    if event.get("event_type") == "query_execution"
]

allowed = sum(
    1 for event in security_events
    if event.get("decision") == "allow"
)

blocked = sum(
    1 for event in security_events
    if event.get("decision") in ("block", "reject")
)

successful = sum(
    1 for event in execution_events
    if event.get("execution_status") == "success"
)

failed = sum(
    1 for event in execution_events
    if event.get("execution_status") == "failed"
)


# =========================================================
# 7. SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown(
        """
        <div class="brand">
            <div class="brand-icon">🛡️</div>
            <div class="brand-name">INTENTGUARD</div>
            <div class="brand-caption">
                AI Business Security Platform
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.button(
        "＋  Start Conversation",
        key="start_conversation_button",
        use_container_width=True,
        type="primary",
        on_click=open_conversation,
    )

    if st.session_state.page == "conversation":

        st.button(
            "＋  New Conversation",
            key="new_conversation_button",
            use_container_width=True,
            on_click=new_conversation,
        )

        st.button(
            "←  Back to Dashboard",
            key="back_dashboard_button",
            use_container_width=True,
            on_click=open_dashboard,
        )

    st.markdown("---")

    st.markdown(
        '<div class="section-label">SYSTEM STATUS</div>',
        unsafe_allow_html=True,
    )

    # Native Streamlit status card: no HTML content here.
    with st.container(key="system_status_card"):
        if db_ok:
            st.markdown("🟢 **Database connected**")
            st.caption("Database is available")
        else:
            st.markdown("🔴 **Database unavailable**")
            st.caption("Check your database connection")

    st.markdown(
        '<div class="section-label">BUSINESS SNAPSHOT</div>',
        unsafe_allow_html=True,
    )

    st.metric("Customers", customers)
    st.metric("Products", products)
    st.metric("Orders", orders)

    st.markdown("---")

    st.caption("INTENTGUARD")
    st.caption("Understand your business.")
    st.caption("Verify before you act.")


# =========================================================
# 8. DASHBOARD PAGE
# =========================================================

if st.session_state.page == "dashboard":

    # Native Streamlit hero: no raw HTML.
    with st.container(border=True):
        st.title("Your business. Under control.")
        st.markdown(
            "An intelligent security layer between natural-language "
            "requests and business data."
        )
        st.caption(
            "🛡️ READ-ONLY ACCESS  •  POLICY CHECKS  •  EXECUTION AUDITING"
        )

    st.write("")

    # KPI CARDS

    k1, k2, k3, k4 = st.columns(4)

    kpi_data = [
        ("CUSTOMERS", customers, "Registered customers"),
        ("PRODUCTS", products, "Available products"),
        ("APPROVED REQUESTS", allowed, "Recorded security approvals"),
        ("BLOCKED / REJECTED", blocked, "Recorded security decisions"),
    ]

    for column, (label, value, note) in zip(
        [k1, k2, k3, k4],
        kpi_data,
    ):
        with column:
            st.markdown(
                f"""
                <div class="kpi">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{value}</div>
                    <div class="kpi-note">{note}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")

    overview_tab, data_tab, activity_tab = st.tabs(
        [
            "◈  Overview",
            "▤  Business Data",
            "⛨  Security Activity",
        ]
    )

    # OVERVIEW

    with overview_tab:
        left, right = st.columns([1.45, 1])

        with left:
            st.markdown("### Platform overview")
            st.caption("Current business and system snapshot")

            if db_ok:
                st.success("Business database is available.")
            else:
                st.error("Database unavailable. Check your database file.")

            st.markdown("#### Security architecture")

            architecture = [
                ("01", "Request inspection",
                 "Checks the original user request."),
                ("02", "AI intent analysis",
                 "Converts natural language into structured intent."),
                ("03", "Policy enforcement",
                 "Rejects unsupported or unsafe operations."),
                ("04", "Approved query execution",
                 "Runs registered read-only database queries."),
                ("05", "Execution audit",
                 "Records execution outcomes and request IDs."),
            ]

            for number, title, description in architecture:
                with st.container(border=True):
                    col1, col2 = st.columns([1, 8])

                    with col1:
                        st.markdown(f"### {number}")

                    with col2:
                        st.markdown(f"**{title}**")
                        st.caption(description)

        with right:
            st.markdown("### Execution summary")
            st.caption("Recorded audit activity")

            st.metric("Successful executions", successful)
            st.metric("Failed executions", failed)
            st.metric("Total recorded executions", len(execution_events))

            st.info(
                "Figures are based on local audit records. "
                "The JSONL audit file is not tamper-proof."
            )

    # BUSINESS DATA

    with data_tab:
        st.markdown("### Business database")
        st.caption(
            "Browse a read-only preview of your business records."
        )

        selected_table = st.selectbox(
            "Select a database table",
            TABLES,
            format_func=lambda value: value.capitalize(),
        )

        frame = get_table_data(selected_table)

        if not frame.empty:
            st.write(
                f"Showing up to 100 records from {selected_table}."
            )
            st.dataframe(
                frame,
                width="stretch",
                hide_index=True,
            )
        else:
            st.warning(
                "No records found or the selected table is unavailable."
            )

    # SECURITY ACTIVITY

    with activity_tab:
        st.markdown("### Security and execution audit")
        st.caption(
            "Review recorded security decisions and execution outcomes."
        )

        if not audit_events:
            st.info(
                "No audit activity yet. Start a conversation "
                "to generate the first event."
            )

        else:
            event_types = sorted({
                event.get("event_type", "unknown")
                for event in audit_events
            })

            selected_event = st.selectbox(
                "Filter event type",
                ["All events"] + event_types,
            )

            filtered_events = audit_events

            if selected_event != "All events":
                filtered_events = [
                    event for event in audit_events
                    if event.get("event_type") == selected_event
                ]

            display_rows = []

            for event in reversed(filtered_events):
                display_rows.append({
                    "Time": str(event.get("time", "—")),
                    "Event": str(event.get("event_type", "—")),
                    "Request ID": str(event.get("request_id", "—")),
                    "Intent": str(
                        event.get("intent", event.get("query_id", "—"))
                    ),
                    "Decision": str(event.get("decision", "—")),
                    "Execution": str(
                        event.get("execution_status", "—")
                    ),
                    "Rows": str(event.get("rows_returned", "—")),
                })

            audit_frame = pd.DataFrame(display_rows).astype(str)

            st.dataframe(
                audit_frame,
                width="stretch",
                hide_index=True,
            )

            st.caption(
                f"Displaying {len(display_rows)} recorded events. "
                "The local JSONL audit file is not tamper-proof."
            )

        if st.button("↻ Refresh audit activity"):
            st.rerun()

    st.divider()
    st.caption("INTENTGUARD · AI Business Security · Dashboard")


# =========================================================
# 9. SEPARATE CONVERSATION PAGE
# =========================================================

elif st.session_state.page == "conversation":

    st.markdown(
        """
        <div class="hero">
            <div class="hero-title">
                INTENTGUARD Conversation
            </div>
            <div class="hero-sub">
                Your business assistant. Ask questions, explore data
                and interact naturally.
            </div>
            <div class="hero-tag">
                🛡️ SECURE BUSINESS ASSISTANCE
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # WELCOME SCREEN

    if not st.session_state.messages:
        st.markdown(
            """
            <div class="chat-welcome">
                <h2>Hello! How can I help you today?</h2>
                <p>
                    I'm INTENTGUARD, your business assistant.
                    You can ask me about products, inventory,
                    sales and customer orders.
                    You can also start with a simple greeting.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("### Try asking")

        suggestion_columns = st.columns(2)

        for index, suggestion in enumerate(SUGGESTIONS):
            with suggestion_columns[index % 2]:
                st.button(
                    suggestion,
                    key=f"chat_suggestion_{index}",
                    use_container_width=True,
                    on_click=submit_suggestion,
                    args=(suggestion,),
                )

    else:
        st.markdown("### Your conversation")

    # DISPLAY MESSAGE HISTORY

    for message in st.session_state.messages:
        with st.chat_message(
            message["role"],
            avatar="🛡️" if message["role"] == "assistant" else "👤",
        ):
            if message["role"] == "user":
                st.markdown(message["content"])

            else:
                outcome = message["outcome"]
                status = outcome.get("status")

                if status in ("chat", "allow"):
                    st.markdown(
                        '<div class="assistant-label">INTENTGUARD</div>',
                        unsafe_allow_html=True,
                    )

                    st.markdown(outcome["message"])

                    if (
                        status == "allow"
                        and outcome.get("columns") is not None
                        and outcome.get("rows") is not None
                    ):
                        result_frame = pd.DataFrame(
                            outcome["rows"],
                            columns=outcome["columns"],
                        )

                        st.dataframe(
                            result_frame,
                            width="stretch",
                            hide_index=True,
                        )

                elif status == "block":
                    st.warning(outcome["message"])

                elif status == "clarify":
                    st.info(outcome["message"])

                elif status == "reject":
                    st.info(outcome["message"])

                else:
                    st.error(
                        outcome.get(
                            "message",
                            "Something went wrong. Please try again.",
                        )
                    )

    # CHAT INPUT

    typed_prompt = st.chat_input("Message INTENTGUARD...")

    pending_prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

    prompt = (typed_prompt or pending_prompt or "").strip()

    if prompt:
        st.session_state.messages.append({
            "role": "user",
            "content": prompt,
        })

        with st.spinner("INTENTGUARD is checking your request..."):
            try:
                outcome = process_request(prompt)

            except Exception as error:
                print(
                    f"[INTENTGUARD - APP ERROR] "
                    f"{type(error).__name__}: {error}"
                )

                outcome = {
                    "status": "error",
                    "message": "Something went wrong. Please try again.",
                }

        st.session_state.messages.append({
            "role": "assistant",
            "outcome": outcome,
        })

        st.rerun()

    st.divider()
    st.caption(
        "INTENTGUARD · Your business data stays protected."
    )


# =========================================================
# 10. APPLICATION FOOTER
# =========================================================

st.markdown(
    f"""
    <div style="
        text-align:center;
        color:#8493A8;
        font-size:11px;
        padding:15px;
    ">
        INTENTGUARD · AI Business Security ·
        Local system · {datetime.now().strftime('%d %b %Y')}
    </div>
    """,
    unsafe_allow_html=True,
)
