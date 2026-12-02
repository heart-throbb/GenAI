import streamlit as st

st.set_page_config(
    page_title="AI Research Assistant",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

page = st.navigation(
    [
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
    ]
)
page.run()
