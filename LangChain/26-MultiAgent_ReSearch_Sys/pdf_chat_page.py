import streamlit as st
from pdf_rag import render_pdf_chat

st.markdown(
    """
    <div class="hero">
        <h1>📄 Intelligent PDF Chat</h1>
        <p>
            Upload your documents, understand their content,
            and ask questions using conversational AI.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

api_key = st.session_state.get("groq_api_key", "").strip()

if not api_key:
    st.warning("🔐 Please enter your Groq API key in the sidebar first.")
    st.stop()

render_pdf_chat(api_key)
