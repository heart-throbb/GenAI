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


def render_pdf_chat():
    st.header("📄 Chat with PDFs")
    st.write("Upload one or more PDFs and ask questions with conversational history.")

    api_key = st.text_input(
        "Groq API key",
        type="password",
        key="pdf_groq_api_key",
    )
    st.caption("Enter your key here; the PDF chat page does not load it from a file.")
    session_id = st.text_input(
        "PDF chat session ID",
        value="default_session",
        key="pdf_chat_session_id",
    ).strip()
    uploaded_files = st.file_uploader(
        "Upload PDF files",
        type="pdf",
        accept_multiple_files=True,
        key="pdf_chat_uploads",
    )

    pdf_files = [
        (uploaded_file.name, uploaded_file.getvalue())
        for uploaded_file in uploaded_files
    ]
    fingerprint = hashlib.sha256()
    for filename, file_bytes in pdf_files:
        fingerprint.update(filename.encode("utf-8"))
        fingerprint.update(file_bytes)
    session_key = f"{session_id}:{fingerprint.hexdigest()}"

    if st.button(
        "Process PDFs",
        disabled=not pdf_files or not api_key.strip() or not session_id,
        key="process_pdf_chat",
    ):
        try:
            with st.spinner("Reading PDFs and creating the search index..."):
                llm = ChatGroq(
                    groq_api_key=api_key.strip(),
                    model_name="openai/gpt-oss-120b",
                )
                chain = build_pdf_rag_chain(pdf_files, llm)
                sessions = st.session_state.setdefault("pdf_rag_sessions", {})
                sessions[session_key] = chain
            st.success("PDFs are ready. Ask a question below.")
        except Exception as error:
            st.error(f"Could not process the uploaded PDFs: {error}")

    sessions = st.session_state.get("pdf_rag_sessions", {})
    chain = sessions.get(session_key)
    if not chain:
        st.info("Upload PDF files and select **Process PDFs** to start a chat.")
        return

    chat_histories = st.session_state["pdf_chat_histories"]
    history = chat_histories.get(session_key, ChatMessageHistory())
    for message in history.messages:
        role = "assistant" if message.type == "ai" else "user"
        with st.chat_message(role):
            st.markdown(message.content)

    question = st.chat_input("Ask a question about your PDFs")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        try:
            with st.chat_message("assistant"):
                with st.spinner("Searching the PDFs..."):
                    response = chain.invoke(
                        {"input": question},
                        config={"configurable": {"session_id": session_key}},
                    )
                st.markdown(response["answer"])
        except Exception as error:
            st.error(f"Could not answer the question: {error}")
