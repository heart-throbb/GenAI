import streamlit as st
from datetime import datetime
from pipeline import run_research_pipeline

st.markdown(
    """
    <div class="hero">
        <h1>🔬 AI Research Assistant</h1>
        <p>
            Conduct intelligent research using autonomous AI agents.
            Discover reliable sources, extract evidence, generate
            reports, verify factual claims against original sources,
            and evaluate research quality.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "research_result" not in st.session_state:
    st.session_state.research_result = None
if "research_topic" not in st.session_state:
    st.session_state.research_topic = ""

api_key = st.session_state.get("groq_api_key", "").strip()

if not api_key:
    st.warning("🔐 Enter your Groq API key in the sidebar to start researching.")


# RESEARCH INPUT
with st.container(border=True):
    topic = st.text_area(
        "What would you like to research?",
        placeholder=(
            "Example: Latest advancements in Retrieval Augmented "
            "Generation (RAG) in 2026"
        ),
        height=110,
        key="research_topic_input",
    )
    run_button = st.button(
        "🚀 Start Research",
        type="primary",
        disabled=not api_key,
    )

if run_button and not topic.strip():
    st.error("Please enter a research topic.")
    run_button = False

# PIPELINE
if run_button:
    st.session_state.research_result = None
    st.session_state.research_topic = topic.strip()
    stage_names = {
        1: "🔎 Search Agent",
        2: "📖 Reader Agent",
        3: "✍️ Writer Chain",
        4: "🛡️ Source Verification Agent",
        5: "🧐 Critic Chain",
    }
    progress_bar = st.progress(0)
    status = st.status(
        "Initializing research pipeline...",
        expanded=True,
    )
    stage_elements = {}
    current_step = 1

    with status:
        for step, name in stage_names.items():
            stage_elements[step] = status.empty()
            stage_elements[step].markdown(f"⏳ **{name}** — Waiting...")

        def progress_callback(step, message):
            global current_step
            current_step = step
            for done in range(1, step):
                stage_elements[done].markdown(f"✅ **{stage_names[done]}** — Completed")
            progress_bar.progress((step - 1) / len(stage_names))
            stage_elements[step].markdown(f"🔄 **{stage_names[step]}** — {message}")

        try:
            result = run_research_pipeline(
                topic.strip(),
                api_key,
                progress_callback=progress_callback,
            )
            for step, name in stage_names.items():
                stage_elements[step].markdown(f"✅ **{name}** — Completed")

            progress_bar.progress(100)
            result["generated_at"] = datetime.now().strftime("%d %B %Y, %I:%M %p")
            st.session_state.research_result = result
            status.update(
                label="Research completed successfully!",
                state="complete",
                expanded=False,
            )
            st.success("Your research report is ready!")

        except Exception as error:
            stage_elements[current_step].markdown(
                f"❌ **{stage_names[current_step]}** — Failed"
            )
            status.update(
                label="Research pipeline failed",
                state="error",
                expanded=True,
            )
            st.error(f"Research failed: {error}")


# RESULTS

if st.session_state.research_result:
    result = st.session_state.research_result
    st.divider()
    st.header("📊 Research Dashboard")
    info_col, clear_col = st.columns([3, 1], vertical_alignment="center")
    info_col.caption(f"Topic: {st.session_state.research_topic}")
    if clear_col.button("🗑️ Clear results", width="stretch"):
        st.session_state.research_result = None
        st.session_state.research_topic = ""
        st.rerun()
    sources = result.get("sources", [])
    urls = result.get("urls", [])

    # METRICS
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Sources Scraped", len(sources))
    with col2:
        st.metric("Search URLs", len(urls))
    with col3:
        st.metric("Research Stages", 5)

    # TABS
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "📝 Final Report",
            "🔎 Search Results",
            "📚 Research Sources",
            "🛡️ Verification",
            "🧐 Critic Feedback",
        ]
    )

    # FINAL REPORT
    with tab1:
        st.subheader("Generated Research Report")
        report = result.get("report", "")
        report_text = report.content if hasattr(report, "content") else str(report)
        st.markdown(report_text)
        st.divider()
        st.download_button(
            "⬇️ Download Research Report",
            data=report_text,
            file_name="research_report.md",
            mime="text/markdown",
            width="stretch",
        )

    # SEARCH RESULTS
    with tab2:
        st.subheader("Search Agent Output")
        search_results = result.get(
            "search_results",
            "No search results available.",
        )
        st.markdown(str(search_results))

    # SCRAPED SOURCES

    with tab3:
        st.subheader("📚 Scraped Research Sources")
        if sources:
            for index, source in enumerate(sources, start=1):
                with st.expander(
                    f"📄 Source {index}: {source.get('url', 'Unknown URL')}"
                ):
                    st.markdown(f"**Original URL:** {source.get('url', '')}")
                    st.markdown(source.get("content", ""))

        else:
            st.info("No scraped sources available.")

        st.divider()
        st.subheader("📖 Reader Agent Analysis")
        st.markdown(
            str(
                result.get(
                    "scraped_content",
                    "No reader analysis available.",
                )
            )
        )

    # SOURCE VERIFICATION
    with tab4:
        st.subheader("🛡️ Source Verification & Fact-Checking")
        verification = result.get("verification", {})
        claims = verification.get("claims", [])

        summary = verification.get("overall_summary", "")
        if summary:
            st.info(summary)

        if verification.get("parse_error"):
            st.warning(
                "The verifier response could not be parsed into claim-level results. "
                "The original response is available below."
            )
            with st.expander("Raw verifier response and diagnostics"):
                raw_text = result.get("verification_raw", "")

                st.write("**Verifier text output:**")
                st.code(
                    raw_text or "(The verifier returned empty text.)", language="text"
                )

                st.write("**Verifier response diagnostics:**")
                st.json(result.get("verification_debug", {}))

        if claims:
            counts = {
                "supported": 0,
                "partially_supported": 0,
                "unsupported": 0,
                "contradicted": 0,
                "unable_to_verify": 0,
            }
            for claim in claims:
                status_key = claim.get("status", "unable_to_verify")
                counts[status_key] = counts.get(status_key, 0) + 1

            metric_cols = st.columns(5)
            metric_labels = [
                ("Supported", "supported"),
                ("Partial", "partially_supported"),
                ("Unsupported", "unsupported"),
                ("Contradicted", "contradicted"),
                ("Unable to verify", "unable_to_verify"),
            ]
            for column, (label, key) in zip(metric_cols, metric_labels):
                column.metric(label, counts.get(key, 0))

            st.caption(
                "These classifications are model-assisted assessments against the "
                "retrieved source text, not a guarantee of truth."
            )

            for index, claim in enumerate(claims, start=1):
                status_key = claim.get("status", "unable_to_verify")
                status_label = status_key.replace("_", " ").title()
                with st.expander(
                    f"Claim {index}: {claim.get('claim', 'Unspecified claim')} — {status_label}",
                    expanded=(status_key in ("unsupported", "contradicted")),
                ):
                    if status_key == "supported":
                        st.success(status_label)
                    elif status_key in ("partially_supported", "unable_to_verify"):
                        st.warning(status_label)
                    else:
                        st.error(status_label)

                    st.write(claim.get("explanation", "No explanation provided."))

                    evidence = claim.get("evidence", [])
                    if evidence:
                        st.markdown("**Evidence from original sources**")
                        for item in evidence:
                            quote = item.get("quote", "")
                            source_url = item.get("source_url", "")
                            if quote:
                                st.markdown(f"> {quote}")
                            if source_url:
                                st.markdown(f"[Open source]({source_url})")
                    else:
                        st.caption("No supporting quotation was returned.")
        else:
            st.info(
                "No claim-level verification results are available. "
                "Check the raw verifier response if parsing failed."
            )

        refreshed_sources = result.get("verification_sources", [])
        if refreshed_sources:
            with st.expander("Source refresh details"):
                for source in refreshed_sources:
                    icon = "✅" if source.get("refreshed") else "⚠️"
                    st.markdown(f"{icon} [{source['url']}]({source['url']})")
                    st.caption(source.get("refresh_note", ""))

    # CRITIC FEEDBACK
    with tab5:
        st.subheader("🧐 Critic's Evaluation")
        feedback = result.get("feedback", "")
        feedback_text = (
            feedback.content if hasattr(feedback, "content") else str(feedback)
        )

        st.markdown(feedback_text)
    st.divider()
    st.caption(f"Report generated on {result.get('generated_at', 'unknown date')}")

elif not run_button:
    st.info(
        "👋 Enter a research topic and select Start Research "
        "to begin your AI-powered research journey."
    )
