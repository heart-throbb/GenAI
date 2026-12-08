import streamlit as st

st.set_page_config(
    page_title="AI Research Suite",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "groq_api_key" not in st.session_state:
    st.session_state.groq_api_key = ""

st.markdown(
    """
    <style>
    :root {
        color-scheme: dark;
        --canvas: #090e19;
        --panel: #111a2b;
        --panel-raised: #172338;
        --panel-hover: #1c2a42;
        --border: #263650;
        --text: #e8eef8;
        --muted: #9aa9bf;
        --accent: #818cf8;
        --accent-bright: #38bdf8;
    }

    html, body, [class*="css"] {
        font-family: Inter, ui-sans-serif, system-ui, -apple-system,
            BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    .stApp {
        color: var(--text);
        background:
            radial-gradient(ellipse at 12% 0%, rgba(56, 189, 248, 0.09), transparent 34rem),
            radial-gradient(ellipse at 88% 8%, rgba(129, 140, 248, 0.10), transparent 32rem),
            var(--canvas);
    }
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: transparent;
    }
    [data-testid="stHeader"] {
        background: rgba(9, 14, 25, 0.78);
        border-bottom: 1px solid rgba(38, 54, 80, 0.65);
    }
    [data-testid="stToolbar"] {
        right: 1.5rem;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1524 0%, #101a2b 62%, #111a2b 100%);
        border-right: 1px solid var(--border);
    }
    [data-testid="stSidebar"] > div:first-child {
        background: transparent;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: var(--text);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: var(--muted);
    }
    [data-testid="stSidebar"] [data-testid="stPageLink"] a {
        border: 1px solid transparent;
        border-radius: 10px;
        color: #cbd6e8;
        transition: background 160ms ease, border-color 160ms ease;
    }
    [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
        background: rgba(129, 140, 248, 0.12);
        border-color: rgba(129, 140, 248, 0.24);
        color: #fff;
    }
    [data-testid="stSidebar"] input {
        background: #0a1220 !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        color: var(--text) !important;
    }
    .block-container {
        max-width: 1380px;
        padding: 2.4rem 2rem 4rem;
    }
    .hero {
        position: relative;
        overflow: hidden;
        background:
            radial-gradient(circle at 90% 10%, rgba(56, 189, 248, 0.22), transparent 18rem),
            linear-gradient(120deg, #14233b 0%, #1b2250 58%, #302459 100%);
        padding: clamp(24px, 4vw, 42px);
        border: 1px solid rgba(148, 163, 255, 0.24);
        border-radius: 22px;
        margin-bottom: 28px;
        box-shadow: 0 24px 70px rgba(0, 0, 0, 0.24);
    }
    .hero h1 {
        color: #f8fbff !important;
        font-size: clamp(28px, 3.2vw, 40px);
        font-weight: 800;
        letter-spacing: -0.035em;
        margin: 0 0 10px;
    }
    .hero p {
        max-width: 760px;
        color: #c3d2e8 !important;
        font-size: 16px;
        line-height: 1.65;
        margin: 0;
    }
    .section-card {
        background: linear-gradient(145deg, rgba(23, 35, 56, 0.96), rgba(17, 26, 43, 0.96));
        padding: 20px;
        border: 1px solid var(--border);
        border-radius: 16px;
        margin-bottom: 14px;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.12);
    }
    .section-card h4 {
        color: var(--text);
        overflow-wrap: anywhere;
        margin: 0 0 8px;
    }
    .section-card p {
        color: var(--muted);
        margin: 0;
    }
    h1, h2, h3, h4, h5, h6 {
        color: var(--text);
        letter-spacing: -0.02em;
    }
    p, label, [data-testid="stMarkdownContainer"] {
        color: var(--text);
    }
    [data-testid="stCaptionContainer"],
    [data-testid="stHelp"] {
        color: var(--muted);
    }
    a {
        color: #7dd3fc !important;
    }
    hr {
        border-color: var(--border);
    }
    input, textarea {
        background: #0d1626 !important;
        color: var(--text) !important;
        border-color: var(--border) !important;
        border-radius: 10px !important;
    }
    input::placeholder, textarea::placeholder {
        color: #7788a2 !important;
    }
    [data-baseweb="select"] > div,
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] {
        background: #0d1626 !important;
        border-color: var(--border) !important;
        border-radius: 10px !important;
    }
    .stButton > button {
        min-height: 44px;
        border: 1px solid var(--border);
        border-radius: 11px;
        background: var(--panel-raised);
        color: var(--text);
        font-weight: 600;
        transition: transform 160ms ease, box-shadow 160ms ease,
            background 160ms ease, border-color 160ms ease;
    }
    .stButton > button:hover,
    .stDownloadButton > button:hover {
        border-color: rgba(129, 140, 248, 0.65);
        background: var(--panel-hover);
        color: #fff;
        transform: translateY(-1px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
    }
    .stButton > button[kind="primary"],
    .stDownloadButton > button {
        border: 1px solid rgba(165, 180, 252, 0.4);
        background: linear-gradient(115deg, #6366f1, #4f74e8 60%, #168db7);
        color: #fff;
        box-shadow: 0 8px 24px rgba(79, 112, 232, 0.22);
    }
    .stButton > button:disabled {
        border-color: #263349;
        background: #172235;
        color: #65748c;
        box-shadow: none;
        transform: none;
    }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #172338, #111a2b);
        padding: 18px;
        border: 1px solid var(--border);
        border-radius: 15px;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.12);
    }
    [data-testid="stMetricLabel"] {
        color: var(--muted);
    }
    [data-testid="stMetricValue"] {
        color: #f3f7ff;
    }
    [data-testid="stTabs"] [role="tablist"] {
        gap: 8px;
        border-bottom: 1px solid var(--border);
    }
    [data-testid="stTabs"] button {
        font-weight: 600;
        color: var(--muted);
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
        color: #a5b4fc !important;
    }
    [data-testid="stAlert"],
    [data-testid="stStatusWidget"] {
        background: rgba(17, 26, 43, 0.88);
        border: 1px solid var(--border);
        border-radius: 13px;
        color: var(--text);
    }
    [data-testid="stFileUploader"] section {
        background: rgba(17, 26, 43, 0.72);
        border: 1px dashed #3b4e6b;
        border-radius: 15px;
    }
    [data-testid="stFileUploader"] section:hover {
        border-color: var(--accent);
        background: rgba(23, 35, 56, 0.9);
    }
    [data-testid="stChatMessage"] {
        background: rgba(17, 26, 43, 0.78);
        border: 1px solid var(--border);
        border-radius: 15px;
        padding: 14px 18px;
    }
    details {
        background: rgba(17, 26, 43, 0.76);
        border: 1px solid var(--border);
        border-radius: 12px;
    }
    ::selection {
        background: rgba(129, 140, 248, 0.42);
    }
    .sidebar-brand {
        font-size: 23px;
        font-weight: 800;
        color: #f8fbff;
        margin-bottom: 0;
    }
    .sidebar-caption {
        font-size: 12px;
        color: var(--muted);
    }
    @media (max-width: 700px) {
        .block-container {
            padding: 1.4rem 1rem 2.5rem;
        }
        .hero {
            border-radius: 17px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# SIDEBAR
with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">🔬 AI Research Suite</div>
        <div class="sidebar-caption">
            Intelligent Research & Document Workspace
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()
    st.markdown("### 🔐 API Configuration")
    st.text_input(
        "Groq API Key",
        type="password",
        key="groq_api_key",
        placeholder="Enter your Groq API key",
        help="Used by the Research Assistant, PDF Chat and Summarizer.",
    )
    if st.session_state.groq_api_key.strip():
        st.success("API key entered for this session.")
    else:
        st.info("Enter your API key to use AI features.")
    st.caption(
        "Your key is kept in Streamlit session state and is not saved to a file."
    )
    st.divider()
    st.markdown("### 🧠 Research Architecture")
    st.markdown("""
        **Research Pipeline**
        🔎 Search Agent
        📖 Reader Agent
        ✍️ Writer Chain
        🛡️ Source Verification Agent
        🧐 Critic Chain
        """)
    st.divider()
    st.markdown("### 🛠️ Available Tools")
    st.markdown("""
        🌐 Web Search
        📄 PDF Intelligence
        🎥 YouTube Summarization
        📝 Website Summarization
        """)
    st.divider()
    st.caption("AI Research Suite · Powered by LangChain & Groq")

# PAGE NAVIGATION
pages = [
    st.Page(
        "research_page.py",
        title="Research Assistant",
        icon="🔬",
        default=True,
    ),
    st.Page(
        "pdf_chat_page.py",
        title="PDF Chat",
        icon="📄",
    ),
    st.Page(
        "summarizer_page.py",
        title="URL & YouTube Summarizer",
        icon="🦜",
    ),
]

navigation = st.navigation(pages)
navigation.run()
