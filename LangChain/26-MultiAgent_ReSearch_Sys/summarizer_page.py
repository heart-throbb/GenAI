import validators
import streamlit as st
from datetime import datetime
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain_classic.chains.summarize import load_summarize_chain
from langchain_community.document_loaders import (
    YoutubeLoader,
    UnstructuredURLLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

st.markdown(
    """
    <div class="hero">
        <h1>🦜 URL & YouTube Summarizer</h1>
        <p>
            Transform lengthy websites and YouTube videos into
            concise, meaningful AI-generated summaries.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

api_key = st.session_state.get("groq_api_key", "").strip()
if not api_key:
    st.warning(
        "🔐 Please enter your Groq API key in the sidebar "
        "before using the summarizer."
    )
    st.stop()

# SUMMARIZER PROMPTS
map_prompt = PromptTemplate(
    template="""
    You are an expert content analyst.

    Summarize the following section of a document.

    Extract:
    - Main ideas
    - Important facts
    - Key arguments
    - Important statistics
    - Relevant examples

    Do not invent information.

    Content:
    {text}

    Summary:
    """,
    input_variables=["text"],
)

combine_prompt = PromptTemplate(
    template="""
    You are an expert research summarizer.

    Combine the following partial summaries into one
    comprehensive and coherent summary.

    Requirements:
    - Keep the summary under 300 words.
    - Preserve the most important information.
    - Remove repetitive information.
    - Maintain factual accuracy.
    - Use clear headings and bullet points where useful.
    - Do not introduce unsupported information.

    Partial summaries:
    {text}

    Final Summary:
    """,
    input_variables=["text"],
)

# MAIN INPUT SECTION
st.subheader("📥 Enter Content Source")
col1, col2 = st.columns([3, 1])
with col1:
    source_url = st.text_input(
        "Website or YouTube URL",
        placeholder="https://www.youtube.com/watch?v=...",
        help="Paste a public website or YouTube video URL.",
        key="summarizer_url",
    )
with col2:
    st.write("")
    st.write("")
    summarize_button = st.button(
        "✨ Generate Summary",
        type="primary",
        use_container_width=True,
    )

# INFORMATION CARDS
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(
        """
        <div class="section-card">
            <h3>🎥 YouTube</h3>
            <p>Summarize video transcripts and extract key ideas.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with col2:
    st.markdown(
        """
        <div class="section-card">
            <h3>🌐 Websites</h3>
            <p>Extract and summarize online articles and webpages.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with col3:
    st.markdown(
        """
        <div class="section-card">
            <h3>⚡ Map-Reduce</h3>
            <p>Process lengthy content using intelligent text chunking.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# SUMMARIZATION PROCESS
if summarize_button:
    if not source_url.strip():
        st.error("Please enter a URL.")
    elif not validators.url(source_url.strip()):
        st.error("Please enter a valid URL.")
    else:
        try:
            url = source_url.strip()
            # Initialize LLM
            llm = ChatGroq(
                groq_api_key=api_key,
                model_name="openai/gpt-oss-120b",
                temperature=0,
            )
            progress = st.progress(0)
            status = st.status(
                "Initializing summarization...",
                expanded=True,
            )
            with status:
                # LOAD CONTENT

                status.write("📥 Loading source content...")
                if "youtube.com" in url or "youtu.be" in url:
                    # loader = YoutubeLoader.from_youtube_url(
                    #     url,
                    #     add_video_info=True,
                    # )
                    loader = YoutubeLoader.from_youtube_url(
                        url,
                        add_video_info=False,
                        language=["en", "ur"],
                    )

                    documents = loader.load()

                    if not documents:
                        raise ValueError(
                            "No transcript was found. This video may not have "
                            "captions enabled or accessible."
                        )
                    source_type = "YouTube Video"
                else:
                    loader = UnstructuredURLLoader(
                        urls=[url],
                        ssl_verify=True,
                        headers={"User-Agent": "Mozilla/5.0"},
                    )
                    source_type = "Website"
                documents = loader.load()

                if not documents:
                    raise ValueError("No readable content was extracted from this URL.")
                progress.progress(25)

                # SPLIT DOCUMENTS
                status.write("✂️ Splitting content into chunks...")
                splitter = RecursiveCharacterTextSplitter(
                    chunk_size=3000,
                    chunk_overlap=200,
                )
                split_docs = splitter.split_documents(documents)
                if not split_docs:
                    raise ValueError(
                        "The source did not contain enough extractable text."
                    )
                progress.progress(45)

                #  MAP REDUCE CHAIN
                status.write("🧠 Generating AI summary...")
                chain = load_summarize_chain(
                    llm,
                    chain_type="map_reduce",
                    map_prompt=map_prompt,
                    combine_prompt=combine_prompt,
                    verbose=False,
                )

                result = chain.invoke({"input_documents": split_docs})
                summary = result["output_text"]
                if not summary.strip():
                    raise ValueError("The AI returned an empty summary.")
                progress.progress(100)
                status.update(
                    label="Summarization completed successfully!",
                    state="complete",
                    expanded=False,
                )

            #  SAVE RESULT
            st.session_state.summarizer_result = {
                "summary": summary,
                "url": url,
                "source_type": source_type,
                "chunks": len(split_docs),
                "characters": sum(len(doc.page_content) for doc in documents),
                "generated_at": datetime.now().strftime("%d %B %Y, %I:%M %p"),
            }
            st.success("Your summary is ready!")

        except Exception as error:
            st.error("Unable to summarize this content.")
            with st.expander("View error details"):
                st.code(f"{type(error).__name__}: {error}")

# DISPLAY RESULTS

if st.session_state.get("summarizer_result"):
    result = st.session_state.summarizer_result
    st.divider()
    st.header("📝 Generated Summary")
    st.caption(
        f"Source: {result['source_type']} | " f"Generated: {result['generated_at']}"
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Content Chunks", result["chunks"])
    with col2:
        st.metric(
            "Extracted Characters",
            f"{result['characters']:,}",
        )
    with col3:
        st.metric("Source Type", result["source_type"])
    st.markdown(
        """
        <div class="section-card">
            <h3>✨ AI Summary</h3>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(result["summary"])
    st.divider()
    st.markdown("### 📎 Source Information")
    st.write(result["url"])
    st.download_button(
        "⬇️ Download Summary",
        data=result["summary"],
        file_name="content_summary.md",
        mime="text/markdown",
        use_container_width=True,
    )
    st.caption(f"Generated on {result['generated_at']}")
