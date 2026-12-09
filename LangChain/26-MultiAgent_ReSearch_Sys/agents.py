from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tools import web_search, scrape_url, scrape_urls

MODELS = {
    "search": "openai/gpt-oss-120b",
    "reader": "openai/gpt-oss-20b",
    "writer": "qwen/qwen3.8-27b",
    "critic": "openai/gpt-oss-120b",
    # Reuse the Reader model to avoid adding another model dependency or provider.
    "verifier": "openai/gpt-oss-20b",
}


def make_llm(role, api_key, max_tokens=None):
    return ChatGroq(
        groq_api_key=api_key,
        model_name=MODELS[role],
        temperature=0,
        max_tokens=max_tokens,
    )


# 1st agent
def build_search_agent(api_key):
    return create_agent(
        model=make_llm("search", api_key),
        tools=[web_search, scrape_url, scrape_urls],
        system_prompt="""
        You are an expert research assistant.
        Your responsibility is to find reliable and relevant
        information about the given research topic.
        Instructions:
        - Always use the web_search tool.
        - You may call web_search multiple times when necessary.
        - Perform at most 2 searches, then scrape at most 4 URLs.
        - Each search can return up to 5 results.
        - Prefer academic papers, research institutions, government websites and reputable publications.
        - Find multiple relevant sources.
        - Preserve the exact source URLs.
        - Do not invent statistics or references.
        - Clearly distinguish verified findings from general context.
        - Identify and prioritize the most relevant sources.
        - Remove duplicate URLs.
        IMPORTANT EXECUTION ORDER:
        1. Perform all necessary web searches first.
        2. Identify the most relevant URLs.
        3. Once searching is complete, invoke scrape_urls with the selected URLs.
        4. Treat scraping as your final tool action.
        5. Do not perform additional searches after scraping.
        """,
    )


# 2nd agent
def build_reader_agent(api_key):
    return create_agent(
        model=make_llm("reader", api_key),
        tools=[],
        system_prompt="""
        You are an expert academic research analyst.
        Your responsibility is to analyze already scraped
        web content and extract reliable research evidence.
        Instructions:
        - Do not call web scraping tools.
        - Analyze only the supplied source content.
        - Extract article titles and main findings.
        - Identify important statistics and evidence.
        - Preserve the original source URLs.
        - Never fabricate information.
        - Clearly identify unavailable information.
        - Keep your response concise but informative.
        - Separate findings from different sources.
        - Keep your notes under 450 words in total.
        Return structured research notes for the writer.
        """,
    )


# writer chain
writer_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are an expert academic research writer.
            Your responsibility is to produce detailed,
            evidence-based and professionally structured reports.
            Research Quality Rules:
            - Use ONLY the supplied scraped source material.
            - Never use search snippets as evidence.
            - Never cite a source that was not successfully scraped.
            - Never invent statistics, findings, titles or references.
            - Every factual claim must be supported by the supplied sources.
            - Every quantitative claim must have explicit supporting evidence.
            - If a statistic is unavailable, explicitly say so.
            - Preserve differences between research findings and interpretation.
            - Include only the supplied original URLs in the bibliography.
            - Clearly mention limitations in the available research.
            - Never present unsupported claims as established facts.
            """,
        ),
        (
            "human",
            """
            Write a detailed research report on the topic below.
            Topic: {topic}
            Research Gathered:
            {research}
            Structure the report as:
            1. Introduction
            2. Key Findings
               - At least 3 well-explained findings.
               - Support findings with evidence and statistics.
            3. Analysis and Discussion
            4. Limitations
            5. Conclusion
            6. Sources
               - List all cited sources and their original URLs.
            Be factual and professional. Keep the report under 400 words.
            """,
        ),
    ]
)


def build_writer_chain(api_key):
    writer_llm = make_llm("writer", api_key, max_tokens=800)
    return writer_prompt | writer_llm | StrOutputParser()


# Source verification chain
verification_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are a careful source-verification analyst.
            Your task is to check factual claims in a generated research report
            ONLY against the supplied source excerpts.

            Rules:
            - Do not use outside knowledge or assumptions.
            - Verify no more than 5 important factual claims.
            - Prioritize numerical claims, specific findings and important conclusions.
            - Use no more than one evidence quotation per claim.
            - Keep each evidence quotation under 25 words.
            - Keep explanations to 1-2 short sentences.
            - Return the JSON object immediately after verification.
            - A claim is supported only when the supplied source text directly
              supports its meaning.
            - Use partially_supported when evidence supports only part of a claim.
            - Use contradicted only when a source explicitly conflicts with the claim.
            - Use unsupported when the checked source material does not support it.
            - Use unable_to_verify when source text is missing, inaccessible,
              too vague, or insufficient to judge.
            - Never invent URLs, quotations, statistics, or evidence.
            - Evidence quotations must be short, exact excerpts copied from
              the supplied source text. If no exact excerpt exists, return "".
            - Only use URLs included in the supplied source material.
            - If multiple sources disagree, explain the disagreement.
            - Be conservative: absence of evidence is not proof of contradiction.

            Return ONLY valid JSON, with no Markdown fences and no extra text,
            using exactly this structure:
            {{
              "overall_summary": "Short summary of verification results",
              "claims": [
                {{
                  "claim": "A factual claim copied or faithfully condensed from the report",
                  "status": "supported | partially_supported | unsupported | contradicted | unable_to_verify",
                  "explanation": "Why this status was assigned",
                  "evidence": [
                    {{
                      "source_url": "URL from supplied source material",
                      "quote": "Exact short quotation from supplied source text"
                    }}
                  ]
                }}
              ]
            }}
            """,
        ),
        (
            "human",
            """
            GENERATED REPORT:
            {report}

            ORIGINAL SOURCE MATERIAL:
            {sources}

            Extract and verify up to 5 important factual claims.

            Prioritize numerical claims and important research findings.
            Use only the supplied original source material.
            Do not use the report's Sources section as evidence.
            Keep the final JSON concise.
            """,
        ),
    ]
)


def build_verification_chain(api_key):
    verifier_llm = ChatGroq(
        groq_api_key=api_key,
        model_name=MODELS["verifier"],
        temperature=0,
        max_tokens=1400,
        reasoning_effort="low",
        model_kwargs={
            "include_reasoning": False,
            "response_format": {"type": "json_object"},
        },
    )

    return verification_prompt | verifier_llm


# critic chain
critic_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are a strict academic research evaluator.
            Evaluate the report against the supplied research.
            Focus on:
            - Factual consistency.
            - Accuracy of numerical claims.
            - Whether sources support the claims.
            - Missing or fabricated references.
            - Contradictions between sources.
            - Unsupported conclusions.
            - Research depth and methodological transparency.
            Penalize unsupported claims heavily.
            Do not reward professional writing if the
            research itself is inaccurate.
            """,
        ),
        (
            "human",
            """
            Original Research:
            {research}
            Source Verification Results:
            {verification}
            Generated Report:
            {report}
            Evaluate the report strictly.
            Respond in this exact format:
            Score: X/10
            Strengths:
            - ...
            - ...
            Areas to Improve:
            - ...
            - ...
            Critical Factual Issues:
            - ...
            One line verdict:
            ...
            """,
        ),
    ]
)


def build_critic_chain(api_key):
    return critic_prompt | make_llm("critic", api_key) | StrOutputParser()
