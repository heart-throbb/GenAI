import hashlib
import tempfile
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
        for index, (_, file_bytes) in enumerate(pdf_files):
            pdf_path = Path(temp_dir) / f"{index}.pdf"
            pdf_path.write_bytes(file_bytes)
            documents.extend(PyPDFLoader(str(pdf_path)).load())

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


def render_pdf_chat(api_key):
    st.subheader("📚 Document Workspace")
    st.write(
        "Upload one or multiple PDF documents and interact "
        "with them using conversational AI."
    )

    # SESSION ID
    session_id = st.text_input(
        "Chat Session Name",
        value="default_session",
        key="pdf_chat_session_id",
        placeholder="Enter a session name",
    ).strip()

    # PDF UPLOAD
    uploaded_files = st.file_uploader(
        "📎 Upload PDF Documents",
        type=["pdf"],
        accept_multiple_files=True,
        key="pdf_chat_uploads",
        help="You can upload multiple PDF files.",
    )

    pdf_files = [
        (uploaded_file.name, uploaded_file.getvalue())
        for uploaded_file in (uploaded_files or [])
    ]

    # FINGERPRINT
    fingerprint = hashlib.sha256()
    for filename, file_bytes in pdf_files:
        fingerprint.update(filename.encode("utf-8"))
        fingerprint.update(file_bytes)
    session_key = f"{session_id}:{fingerprint.hexdigest()}"

    # DOCUMENT INFORMATION
    if pdf_files:
        st.divider()
        st.subheader("📄 Uploaded Documents")
        cols = st.columns(min(len(pdf_files), 3))
        for index, (filename, file_bytes) in enumerate(pdf_files):
            with cols[index % len(cols)]:
                st.markdown(
                    f"""
                    <div class="section-card">
                        <h4>📄 {filename}</h4>
                        <p>{len(file_bytes) / 1024:.1f} KB</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # PROCESS BUTTON
    process_col, clear_col = st.columns([3, 1])
    with process_col:
        process_button = st.button(
            "⚡ Process Documents",
            type="primary",
            use_container_width=True,
            disabled=(not pdf_files or not api_key.strip() or not session_id),
            key="process_pdf_chat",
        )
    with clear_col:
        clear_button = st.button(
            "🗑️ Clear Chat",
            use_container_width=True,
        )

    # PROCESS DOCUMENTS
    if process_button:
        try:
            with st.spinner("Reading documents and creating vector embeddings..."):
                llm = ChatGroq(
                    groq_api_key=api_key.strip(),
                    model_name="openai/gpt-oss-120b",
                    temperature=0,
                )
                chain = build_pdf_rag_chain(
                    pdf_files,
                    llm,
                )
                sessions = st.session_state.setdefault(
                    "pdf_rag_sessions",
                    {},
                )
                sessions[session_key] = chain
                st.session_state.pdf_active_session = session_key
            st.success("Your documents have been processed successfully!")
        except Exception as error:
            st.error(f"Could not process documents: {error}")

    # GET ACTIVE CHAIN
    sessions = st.session_state.get(
        "pdf_rag_sessions",
        {},
    )
    chain = sessions.get(session_key)

    # CLEAR CHAT
    if clear_button:
        histories = st.session_state.get(
            "pdf_chat_histories",
            {},
        )
        if session_key in histories:
            histories[session_key].clear()
        st.rerun()

    # CHAT INTERFACE
    if not chain:
        st.info(
            "📥 Upload your PDF files and click "
            "**Process Documents** to start chatting."
        )
        return
    st.divider()
    st.subheader("💬 Conversation")
    chat_histories = st.session_state.get(
        "pdf_chat_histories",
        {},
    )
    history = chat_histories.get(
        session_key,
        ChatMessageHistory(),
    )

    # DISPLAY HISTORY
    for message in history.messages:
        role = "assistant" if message.type == "ai" else "user"
        with st.chat_message(role):
            st.markdown(message.content)

    # CHAT INPUT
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

                # SOURCE CITATIONS
                retrieved_docs = response.get(
                    "context",
                    [],
                )
                if retrieved_docs:
                    with st.expander("📚 View Retrieved Sources"):
                        for index, document in enumerate(
                            retrieved_docs,
                            start=1,
                        ):
                            metadata = document.metadata
                            source = metadata.get(
                                "source",
                                "Unknown document",
                            )
                            page = metadata.get(
                                "page",
                                None,
                            )
                            st.markdown(f"**Source {index}:** {source}")
                            if page is not None:
                                st.caption(f"Page {int(page) + 1}")
                            st.write(document.page_content[:700])
                            st.divider()

        except Exception as error:
            st.error(f"Could not answer your question: {error}")
