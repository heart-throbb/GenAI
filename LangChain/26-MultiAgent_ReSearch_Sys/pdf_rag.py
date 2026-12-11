import hashlib
import html
import tempfile
import uuid
from pathlib import Path
import streamlit as st
from langchain_classic.chains import (
    create_history_aware_retriever,
    create_retrieval_chain,
)
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_chroma import Chroma
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


@st.cache_resource
def get_embeddings():
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


def build_pdf_rag_chain(pdf_files, llm):
    documents = []

    with tempfile.TemporaryDirectory() as temp_dir:
        for index, (filename, file_bytes) in enumerate(pdf_files):
            pdf_path = Path(temp_dir) / f"{index}.pdf"
            pdf_path.write_bytes(file_bytes)
            pages = PyPDFLoader(str(pdf_path)).load()
            for page in pages:
                page.metadata["source"] = filename
            documents.extend(pages)

    if not documents:
        raise ValueError("No readable pages were found in the uploaded PDFs.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=200,
    )
    chunks = splitter.split_documents(documents)

    if not chunks:
        raise ValueError("The uploaded PDFs did not contain extractable text.")

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        # A unique name stops documents from mixing between chats and users.
        collection_name=f"pdf-{uuid.uuid4().hex}",
    )

    retriever = vectorstore.as_retriever()

    contextualize_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Given the chat history and the latest question, rewrite the "
                "question as a standalone question when needed. Do not answer it.",
            ),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )

    history_aware_retriever = create_history_aware_retriever(
        llm,
        retriever,
        contextualize_prompt,
    )

    answer_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "Answer the question using only the retrieved PDF context. "
                "If the answer is not in the documents, say you do not know. "
                "Keep the answer concise and under three sentences.\n\n{context}",
            ),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )

    answer_chain = create_stuff_documents_chain(llm, answer_prompt)
    rag_chain = create_retrieval_chain(history_aware_retriever, answer_chain)
    chat_histories = st.session_state.setdefault("pdf_chat_histories", {})

    def get_session_history(session_key):
        return chat_histories.setdefault(session_key, ChatMessageHistory())

    return RunnableWithMessageHistory(
        rag_chain,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
        output_messages_key="answer",
    )


def render_sources(documents):
    with st.expander("📚 View Retrieved Sources"):
        for index, document in enumerate(documents, start=1):
            source = document.metadata.get("source", "Unknown document")
            page = document.metadata.get("page")
            label = f"**Source {index}:** {source}"
            if page is not None:
                label += f" · page {int(page) + 1}"
            st.markdown(label)
            st.caption(document.page_content[:700])


def render_pdf_chat(api_key):
    active = st.session_state.setdefault("pdf_active", {})
    sessions = st.session_state.setdefault("pdf_rag_sessions", {})
    histories = st.session_state.setdefault("pdf_chat_histories", {})
    all_sources = st.session_state.setdefault("pdf_sources", {})

    # SETUP
    with st.container(border=True):
        st.session_state.setdefault("pdf_chat_session_id", "default_session")
        session_id = st.text_input(
            "Chat Session Name",
            key="pdf_chat_session_id",
            placeholder="Enter a session name",
        ).strip()

        uploaded_files = st.file_uploader(
            "Upload PDF documents",
            type=["pdf"],
            accept_multiple_files=True,
            key="pdf_chat_uploads",
        )
        pdf_files = [(file.name, file.getvalue()) for file in (uploaded_files or [])]

        process_button = st.button(
            "⚡ Process Documents",
            type="primary",
            disabled=not pdf_files or not session_id,
            key="process_pdf_chat",
        )

    for filename, file_bytes in pdf_files:
        st.markdown(f"📄 {html.escape(filename)} · {len(file_bytes) / 1024:.1f} KB")

    # Which document set is this? With no upload (for example after switching
    # pages) reuse the last one processed under this session name.
    if pdf_files:
        fingerprint = hashlib.sha256()
        for filename, file_bytes in pdf_files:
            fingerprint.update(filename.encode("utf-8"))
            fingerprint.update(file_bytes)
        session_key = f"{session_id}:{fingerprint.hexdigest()}"
    else:
        session_key = active.get(session_id, {}).get("key")

    # PROCESS DOCUMENTS
    if process_button:
        try:
            with st.spinner("Reading documents and creating vector embeddings..."):
                llm = ChatGroq(
                    groq_api_key=api_key.strip(),
                    model_name="openai/gpt-oss-120b",
                    temperature=0,
                )
                sessions[session_key] = build_pdf_rag_chain(pdf_files, llm)
            st.success("Your documents have been processed successfully!")
        except Exception as error:
            st.error(f"Could not process documents: {error}")

    chain = sessions.get(session_key)
    if not chain:
        st.info(
            "📥 Upload your PDF files and click "
            "**Process Documents** to start chatting."
        )
        return

    if pdf_files:
        active[session_id] = {"key": session_key, "names": [n for n, _ in pdf_files]}

    history = histories.get(session_key, ChatMessageHistory())
    sources = all_sources.setdefault(session_key, {})

    # CONVERSATION
    title_col, clear_col = st.columns([3, 1], vertical_alignment="bottom")
    title_col.subheader("💬 Conversation")
    if clear_col.button("🗑️ Clear Chat", width="stretch"):
        history.clear()
        sources.clear()
        st.rerun()
    names = active.get(session_id, {}).get("names", [])
    st.caption("Answering from: " + ", ".join(names))

    for index, message in enumerate(history.messages):
        role = "assistant" if message.type == "ai" else "user"
        with st.chat_message(role):
            st.markdown(message.content)
            if sources.get(index):
                render_sources(sources[index])

    question = st.chat_input("Ask anything about your uploaded documents...")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        try:
            with st.chat_message("assistant"):
                with st.spinner("Searching documents and generating an answer..."):
                    response = chain.invoke(
                        {"input": question},
                        config={"configurable": {"session_id": session_key}},
                    )
                st.markdown(response["answer"])
                documents = response.get("context", [])
                if documents:
                    # Saved by the answer's position so it survives reruns.
                    sources[len(histories[session_key].messages) - 1] = documents
                    render_sources(documents)
        except Exception as error:
            st.error(f"Could not answer your question: {error}")
