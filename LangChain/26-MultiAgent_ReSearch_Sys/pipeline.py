from agents import (
    build_critic_chain,
    build_reader_agent,
    build_search_agent,
    build_verification_chain,
    build_writer_chain,
)
from tools import scrape_single_url
from concurrent.futures import ThreadPoolExecutor
import json
import re
import time


def invoke_with_retry(runnable, inputs, retries=3, wait=60):
    """Invoke a LangChain runnable with a small retry for Groq rate limits."""
    for attempt in range(retries):
        try:
            return runnable.invoke(inputs)
        except Exception as e:
            is_429 = getattr(e, "status_code", None) == 429 or "Error code: 429" in str(
                e
            )
            if is_429 and attempt < retries - 1:
                time.sleep(wait)
                continue
            raise


def _get_text(content):
    """Extract text from a string, LangChain message, or content blocks."""

    # Handle AIMessage and similar LangChain message objects.
    if hasattr(content, "content"):
        content = content.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []

        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text_part = block.get("text", "")
                if text_part:
                    parts.append(text_part)

        return "\n".join(parts)

    return str(content)


def _extract_urls(content):
    """Extract and deduplicate URLs while preserving their order."""
    urls = re.findall(r"https?://[^\s<>\"']+", content)
    urls = [url.rstrip(".,;:!?)]}") for url in urls]
    return list(dict.fromkeys(urls))


def _parse_verification(raw_output, source_text_by_url=None):
    """
    Parse the verifier's JSON response.
    A parsing problem is recorded as a verification warning, not a failed
    research run, so the user's report is still available.
    """
    raw = _get_text(raw_output).strip()
    source_text_by_url = source_text_by_url or {}
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE)

    try:
        # Also tolerate a model that adds a short sentence around the JSON.
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("No JSON object found in verifier response.")
        parsed = json.loads(cleaned[start : end + 1])

        if not isinstance(parsed, dict):
            raise ValueError("Verifier response must be a JSON object.")

        claims = parsed.get("claims", [])
        if not isinstance(claims, list):
            raise ValueError("'claims' must be a list.")

        allowed_statuses = {
            "supported",
            "partially_supported",
            "unsupported",
            "contradicted",
            "unable_to_verify",
        }
        normalized_claims = []

        for claim in claims[:10]:
            if not isinstance(claim, dict):
                continue
            status = str(claim.get("status", "unable_to_verify")).strip().lower()
            if status not in allowed_statuses:
                status = "unable_to_verify"

            evidence = claim.get("evidence", [])
            if not isinstance(evidence, list):
                evidence = []

            normalized_evidence = []
            for item in evidence[:5]:
                if not isinstance(item, dict):
                    continue

                source_url = str(item.get("source_url", "")).strip()
                quote = str(item.get("quote", "")).strip()

                # Only retain citations to URLs that were actually supplied
                # to the verifier. This prevents fabricated source links.
                if source_url not in source_text_by_url:
                    continue

                # The model is instructed to quote exact text. Validate that
                # quotation against the fetched page before displaying it.
                source_text = source_text_by_url[source_url]
                normalized_quote = " ".join(quote.split())
                normalized_source = " ".join(source_text.split())
                if normalized_quote and normalized_quote in normalized_source:
                    normalized_evidence.append(
                        {"source_url": source_url, "quote": quote}
                    )

            explanation = str(claim.get("explanation", "")).strip()
            if (
                status in ("supported", "partially_supported", "contradicted")
                and not normalized_evidence
            ):
                status = "unable_to_verify"
                explanation = (
                    explanation + " No exact, verifiable source quotation was returned."
                ).strip()

            normalized_claims.append(
                {
                    "claim": str(claim.get("claim", "")).strip(),
                    "status": status,
                    "explanation": explanation,
                    "evidence": normalized_evidence,
                }
            )

        return {
            "overall_summary": str(parsed.get("overall_summary", "")).strip(),
            "claims": normalized_claims,
            "parse_error": None,
        }

    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return {
            "overall_summary": (
                "The verifier returned a response that could not be parsed "
                "into the expected structured format."
            ),
            "claims": [],
            "parse_error": str(error),
            "raw_output": raw,
        }


def _refresh_sources_for_verification(scraped_sources):
    """
    Re-fetch the already selected source URLs before verification.
    If a page cannot be fetched again, fall back to the original scrape and
    clearly record that the refreshed page was unavailable.
    """

    def refresh(source):
        refreshed = scrape_single_url(source["url"], max_chars=6000)
        if refreshed.startswith("Could not scrape URL"):
            return {
                "url": source["url"],
                "content": source["content"],
                "refreshed": False,
                "refresh_note": "Refresh failed; original search-stage scrape used.",
            }

        return {
            "url": source["url"],
            "content": refreshed,
            "refreshed": True,
            "refresh_note": "Source page fetched again before verification.",
        }

    if not scraped_sources:
        return []

    with ThreadPoolExecutor(max_workers=min(4, len(scraped_sources))) as executor:
        return list(executor.map(refresh, scraped_sources))


def run_research_pipeline(topic: str, api_key: str, progress_callback=None) -> dict:
    if not api_key.strip():
        raise ValueError("A Groq API key is required to run the research pipeline.")

    state = {}

    def update_progress(step, message):
        print(f"[STEP {step}] {message}")
        if progress_callback:
            progress_callback(step, message)

    try:
        # STAGE 1: SEARCH AGENT
        update_progress(1, "Search Agent is searching and scraping sources...")
        search_agent = build_search_agent(api_key)
        search_result = invoke_with_retry(
            search_agent,
            {
                "messages": [
                    (
                        "user",
                        f"""
                        Research the following topic in detail: {topic}

                        Find reliable and recent sources using web_search.
                        You may perform multiple searches if necessary.

                        After selecting the most relevant sources,
                        scrape them using the available scraping tools.

                        Preserve all original source URLs.
                        """,
                    )
                ]
            },
        )

        messages = search_result["messages"]
        search_outputs = []
        scraped_outputs = []

        for message in messages:
            tool_name = getattr(message, "name", None)
            content = _get_text(message.content)
            if tool_name == "web_search":
                search_outputs.append(content)
            elif tool_name in ("scrape_url", "scrape_urls"):
                scraped_outputs.append(content)

        state["search_results"] = "\n\n".join(search_outputs)
        update_progress(1, "Search completed successfully!")

        # COLLECT SCRAPED SOURCES
        update_progress(2, "Collecting scraped research sources...")
        if not scraped_outputs:
            raise ValueError(
                "Search Agent did not invoke a scraping tool. "
                "Check its system prompt and tool execution."
            )

        scraped_sources = []
        for output in scraped_outputs:
            source_blocks = output.split("\n\n--------------------\n\n")
            for source_content in source_blocks:
                urls = _extract_urls(source_content)
                if not urls:
                    continue
                url = urls[0]
                if any(source["url"] == url for source in scraped_sources):
                    continue
                scraped_sources.append({"url": url, "content": source_content})

        if not scraped_sources:
            raise ValueError("No successfully scraped sources were returned.")

        state["sources"] = scraped_sources
        state["urls"] = [source["url"] for source in scraped_sources]

        print("\nScraped Sources:")
        for index, source in enumerate(scraped_sources, start=1):
            print(f"{index}. {source['url']}")

        # STAGE 2: READER AGENT
        update_progress(2, "Reader Agent is analyzing extracted content...")
        reader_input = "\n\n".join(f"""
            SOURCE {index}
            Original URL: {source["url"]}

            Extracted Content:
            {source["content"]}
            """ for index, source in enumerate(scraped_sources, start=1))

        reader_agent = build_reader_agent(api_key)
        reader_result = invoke_with_retry(
            reader_agent,
            {
                "messages": [
                    {
                        "role": "user",
                        "content": f"""
                        Research topic: {topic}

                        Analyze the following scraped sources.

                        Extract:
                        - Article titles
                        - Main findings
                        - Important statistics
                        - Relevant evidence
                        - Research limitations

                        Preserve every original source URL.
                        Do not invent information.

                        SCRAPED SOURCES:

                        {reader_input}
                        """,
                    }
                ]
            },
        )

        state["scraped_content"] = _get_text(reader_result["messages"][-1].content)
        update_progress(2, "Research analysis completed!")

        # STAGE 3: WRITER CHAIN
        update_progress(3, "Writer is generating the report...")
        allowed_sources = "\n".join(f"- {source['url']}" for source in scraped_sources)

        research_combined = f"""
        ALLOWED SOURCE URLS:
        {allowed_sources}

        READER ANALYSIS:
        {state["scraped_content"][:6000]}

        IMPORTANT:
        Only cite the URLs listed above.
        Do not use search results as evidence.
        Do not introduce external references.
        If the evidence is insufficient, explicitly mention it.
        """

        writer_chain = build_writer_chain(api_key)
        state["report"] = invoke_with_retry(
            writer_chain, {"topic": topic, "research": research_combined}
        )
        update_progress(3, "Research report generated!")

        # STAGE 4: SOURCE VERIFICATION AGENT
        update_progress(
            4,
            "Refreshing original source pages and checking report claims...",
        )
        verification_sources = _refresh_sources_for_verification(scraped_sources)
        state["verification_sources"] = verification_sources

        verification_context = "\n\n".join(f"""
            SOURCE {index}
            URL: {source["url"]}
            Refresh status: {source["refresh_note"]}
            Source text:
            {source["content"][:3000]}
            """ for index, source in enumerate(verification_sources, start=1))

        verification_chain = build_verification_chain(api_key)
        
        verification_response = invoke_with_retry(
            verification_chain,
            {
                "report": state["report"],
                "sources": verification_context[:12000],
            },
        )

        # Extract the actual text returned by the model.
        state["verification_raw"] = _get_text(verification_response)

        # Preserve diagnostic information if the model returns empty text.
        state["verification_debug"] = {
            "response_type": type(verification_response).__name__,
            "content_type": type(
                getattr(verification_response, "content", None)
            ).__name__,
            "content": repr(
                getattr(verification_response, "content", verification_response)
            )[:5000],
            "response_metadata": getattr(
                verification_response, "response_metadata", {}
            ),
            "additional_kwargs": getattr(
                verification_response, "additional_kwargs", {}
            ),
        }

        print("\n[VERIFIER DEBUG]")
        print(json.dumps(
            state["verification_debug"],
            indent=2,
            ensure_ascii=False,
            default=str,
        ))
        print("[END VERIFIER DEBUG]\n")

        verification_source_text = {
            source["url"]: source["content"] for source in verification_sources
        }
        state["verification"] = _parse_verification(
            verification_response,
            source_text_by_url=verification_source_text,
        )
        update_progress(4, "Source verification completed!")

        # STAGE 5: CRITIC CHAIN
        update_progress(5, "Critic is evaluating the report and verification...")
        critic_research = state["scraped_content"][:5000]
        critic_verification = json.dumps(
            state["verification"], ensure_ascii=False, indent=2
        )
        critic_chain = build_critic_chain(api_key)
        state["feedback"] = invoke_with_retry(
            critic_chain,
            {
                "report": state["report"],
                "research": critic_research,
                "verification": critic_verification[:6000],
            },
        )
        update_progress(5, "Report review completed!")

        return state

    except Exception as e:
        print(f"\nPipeline failed: {str(e)}")
        raise


if __name__ == "__main__":
    import getpass

    topic = input("\nEnter a research topic: ")
    api_key = getpass.getpass("Enter your Groq API key: ")
    result = run_research_pipeline(topic, api_key)

    print("\nFINAL REPORT:\n")
    print(result["report"])
    print("\nSOURCE VERIFICATION:\n")
    print(json.dumps(result.get("verification", {}), indent=2, ensure_ascii=False))
    print("\nCRITIC FEEDBACK:\n")
    print(result["feedback"])
