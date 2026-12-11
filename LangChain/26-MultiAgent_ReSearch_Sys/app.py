import streamlit as st

st.set_page_config(
    page_title="AI Research Suite",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.session_state.setdefault("groq_api_key", "")

# Streamlit drops a widget's value when you leave its page. This keeps it.
for key in ("pdf_chat_session_id", "research_topic_input", "summarizer_url"):
    if key in st.session_state:
        st.session_state[key] = st.session_state[key]

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(ellipse at 15% 0%, rgba(56, 189, 248, 0.08), transparent 34rem),
            radial-gradient(ellipse at 85% 5%, rgba(129, 140, 248, 0.10), transparent 32rem),
            #090e19;
    }
    [data-testid="stHeader"] { background: rgba(9, 14, 25, 0.92); }
    .block-container { max-width: 1100px; padding: 3.5rem 2rem 4rem; }
    [data-testid="stSidebar"] { border-right: 1px solid #263650; }

    .brand { font-size: 20px; font-weight: 800; color: #f8fbff; }
    .brand-sub { font-size: 12px; color: #9aa9bf; margin-bottom: 8px; }
    [data-testid="stPageLink"] a { padding: 8px 12px; border-radius: 10px; }
    [data-testid="stPageLink"] a:hover { background: rgba(129, 140, 248, 0.14); }

    .hero {
        padding: 26px 30px;
        margin-bottom: 24px;
        border: 1px solid rgba(148, 163, 255, 0.24);
        border-radius: 18px;
        background: linear-gradient(120deg, #14233b 0%, #1b2250 60%, #2b2257 100%);
    }
    .hero h1 { font-size: 30px; font-weight: 800; color: #f8fbff; padding: 0 0 6px; }
    .hero p { color: #c3d2e8; margin: 0; max-width: 720px; line-height: 1.6; }

    .stButton > button, .stDownloadButton > button {
        min-height: 44px; font-weight: 600;
    }
    .stButton > button[kind="primary"]:not(:disabled) {
        border: none; color: #fff;
        background: linear-gradient(115deg, #6366f1, #4f74e8 60%, #168db7);
    }
    [data-testid="stMetric"] {
        background: #111a2b; border: 1px solid #263650;
        border-radius: 14px; padding: 14px 16px;
    }
    @media (max-width: 700px) {
        .block-container { padding: 3.5rem 1rem 2.5rem; }
        .hero { padding: 20px; }
        .hero h1 { font-size: 24px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# PAGE NAVIGATION (menu is hidden so the links can sit below the brand)
pages = [
    st.Page("research_page.py", title="Research Assistant", icon="🔬", default=True),
    st.Page("pdf_chat_page.py", title="PDF Chat", icon="📄"),
    st.Page("summarizer_page.py", title="URL & YouTube Summarizer", icon="🦜"),
]
navigation = st.navigation(pages, position="hidden")

# SIDEBAR
with st.sidebar:
    st.markdown(
        '<div class="brand">🔬 AI Research Suite</div>'
        '<div class="brand-sub">Research & document workspace</div>',
        unsafe_allow_html=True,
    )
    for page in pages:
        st.page_link(page)
    st.divider()

    st.text_input(
        "Groq API Key",
        type="password",
        key="groq_api_key",
        placeholder="Enter your Groq API key",
        help="Used by all three tools. Kept for this session only, never saved to a file.",
    )
    if st.session_state.groq_api_key.strip():
        st.caption("✅ API key entered")
    else:
        st.caption("🔐 Add your key to use AI features")

    with st.expander("How research works"):
        st.markdown(
            "1. 🔎 Search Agent\n"
            "2. 📖 Reader Agent\n"
            "3. ✍️ Writer Chain\n"
            "4. 🛡️ Source Verification\n"
            "5. 🧐 Critic Chain"
        )
    st.caption("Powered by LangChain & Groq")

navigation.run()
