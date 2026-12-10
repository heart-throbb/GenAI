# AI Research Suite

AI Research Suite is a multi-page Streamlit application that combines
multi-agent web research, source verification, retrieval-augmented
generation (RAG) over PDFs, and long-content summarization. It is built
with LangChain and Groq, with Tavily used for web search.

The application provides three workflows:

1.  **Research Assistant** - searches the web, scrapes sources, analyzes
    evidence, writes a report, verifies factual claims against the
    original source material, and evaluates the final report.
2.  **PDF Chat** - indexes uploaded PDF documents and answers questions
    through conversational retrieval.
3.  **URL and YouTube Summarizer** - extracts content from websites or
    YouTube transcripts and creates a map-reduce summary.

## Application pages

### Research Assistant

The research page accepts a topic and runs a five-stage pipeline:

1.  **Search Agent**
    -   Uses a LangChain agent with web-search and scraping tools.
    -   Runs up to two Tavily searches.
    -   Selects relevant URLs and scrapes up to five unique sources.
    -   Preferentially targets academic papers, research institutions,
        government websites, and reputable publications.
    -   Preserves original source URLs and search context.
2.  **Reader Agent**
    -   Receives extracted source content without scraping tools.
    -   Separates findings by source.
    -   Extracts titles, findings, statistics, evidence, limitations,
        and original URLs.
    -   Produces concise structured research notes, with a prompt limit
        of approximately 450 words.
3.  **Writer Chain**
    -   Uses the Reader Agent's analysis as its primary evidence.
    -   Receives an allowlist of the original scraped source URLs.
    -   Is instructed not to use search snippets as evidence or
        introduce references outside the supplied sources.
    -   Generates a report with an introduction, key findings, analysis
        and discussion, limitations, conclusion, and sources.
    -   Keeps the report under approximately 400 words.
4.  **Source Verification Agent**
    -   Checks important factual claims in the generated report against
        refreshed excerpts from the original scraped URLs.
    -   Does not use outside knowledge or treat the report's
        bibliography as evidence.
    -   Assigns one of five statuses: `supported`,
        `partially_supported`, `unsupported`, `contradicted`, or
        `unable_to_verify`.
    -   Returns a JSON object containing an overall summary and
        claim-level results.
    -   Each claim includes an explanation and evidence entries with a
        source URL and an exact quotation when available.
    -   The pipeline retains the raw model response and parsing
        diagnostics so an empty, malformed, or truncated response can be
        investigated.
    -   The verification UI displays claim-level results when parsing
        succeeds, along with source-refresh details and raw-response
        diagnostics when parsing fails.
5.  **Critic Chain**
    -   Evaluates the report against the research and
        source-verification results.
    -   Scores factual quality out of 10.
    -   Reports strengths, areas to improve, critical factual issues,
        and a one-line verdict.

The UI displays live progress for all five stages. Results are organized
into tabs or sections for the downloadable final report, raw
search-agent output, scraped source content and original URLs, Reader
Agent analysis, source-verification results and diagnostics, and Critic
feedback.

The pipeline state includes search results, scraped source records,
URLs, reader analysis, the generated report, source-verification output,
raw verifier diagnostics, and critic feedback.

### PDF Chat

The PDF workspace supports one or more uploaded PDF files and separate
named chat sessions.

Implemented behavior includes:

-   PDF file upload and basic file-size display
-   Named sessions that isolate chat history
-   A SHA-256 fingerprint of the session name, filenames, and PDF bytes
-   Separate cached RAG chains for each session/document set
-   PDF text loading with `PyPDFLoader`
-   Chunking with a 1,500-character size and 200-character overlap
-   Local embeddings from `all-MiniLM-L6-v2`
-   In-memory Chroma vector storage
-   History-aware standalone-question rewriting
-   Context-only answer generation
-   Chat history retained during the Streamlit session
-   Retrieved document snippets and metadata in an expandable source
    panel
-   A clear-chat action that resets the active session history

The PDF model is `openai/gpt-oss-120b`, with temperature set to `0`.
Answers are constrained to retrieved PDF context and are expected to
remain concise and under three sentences. If the answer is not in the
uploaded documents, the prompt instructs the model to say that it does
not know.

PDF page numbers displayed by the UI are converted from zero-based
metadata to user-facing page numbers.

### URL and YouTube Summarizer

The summarizer page validates and processes public website or YouTube
URLs.

Implemented behavior includes:

-   Valid URL validation through `validators`
-   Automatic YouTube detection for `youtube.com` and `youtu.be`
-   English and Urdu transcript preference for YouTube videos
-   Website extraction through `UnstructuredURLLoader`
-   A custom browser user-agent and SSL verification for website loading
-   Recursive text splitting with 3,000-character chunks and
    200-character overlap
-   A LangChain map-reduce summarization chain
-   Map prompts that extract ideas, facts, arguments, statistics, and
    examples
-   A combine prompt that produces a coherent summary under
    approximately 300 words
-   Chunk count, extracted character count, source type, and generation
    time
-   A downloadable Markdown summary

YouTube summarization depends on transcript availability. A video
without accessible or enabled captions cannot be processed.

## LangChain architecture

### Research pipeline

``` text
Research topic
     |
     v
Search Agent -> Tavily search -> URL scraping
     |
     v
Reader Agent -> structured research evidence
     |
     v
Writer Chain -> evidence-based report
     |
     v
Source Verification Agent -> claim-level evidence checks
     |
     v
Critic Chain -> score and factual review
```

The configured role-specific Groq models are:

  Role                        Model
  --------------------------- -----------------------
  Search Agent                `openai/gpt-oss-120b`
  Reader Agent                `openai/gpt-oss-20b`
  Writer Chain                `qwen/qwen3.8-27b`
  Source Verification Agent   `openai/gpt-oss-20b`
  Critic Chain                `openai/gpt-oss-120b`

The search and reader stages are LangChain agents. The reader is
intentionally created without tools. The writer, verifier, and critic
are prompt-and-model chains. The verifier returns the complete model
message so the pipeline can inspect both its content and response
metadata.

### Source-verification flow

After the report is generated, the pipeline refreshes the original
scraped URLs before verification. It then supplies the verifier with the
report and excerpts from those sources.

The verifier's JSON response is parsed into claim-level results. The
parser checks that the response is valid JSON with the expected
structure, that `claims` is a list, that each claim uses an allowed
status, that evidence URLs belong to the supplied source set, and that
evidence quotations match the supplied source text.

If evidence cannot be matched to the source excerpt, the result is
treated conservatively as `unable_to_verify`. If the response cannot be
parsed, the pipeline preserves the raw response and diagnostics rather
than presenting fabricated claim results.

A successful HTTP fetch does not guarantee that an article's actual
content was retrieved. A site may return a bot challenge, access-denied
page, paywall, or other non-article content. Such material may be
insufficient for verification and should be treated as unavailable
evidence.

### Retry and rate-limit handling

The research pipeline retries runnable invocations up to three times. A
Groq `429` response triggers a 25-second wait before another attempt.
Other errors are raised immediately.

The UI renders the pipeline as Waiting, In progress, Completed, or
Failed. The progress callback updates the Streamlit status and progress
bar.

### Web tools

The search tools support:

-   `web_search(query)` - returns titles, URLs, and 300-character
    snippets
-   `scrape_url(url)` - scrapes one webpage
-   `scrape_urls(urls)` - deduplicates URLs, limits processing to five,
    and scrapes concurrently

Scraping uses a 10-second request timeout, sends a browser user-agent,
removes scripts and non-content elements, limits extracted text to 1,500
characters per URL, returns a title/original URL/content record, and
converts individual URL failures into readable error strings instead of
stopping the whole batch.

The verification stage refreshes the original source URLs and uses the
refreshed text where available. Source refresh is not a guarantee that
the returned page contains usable article text.

## Project structure

``` text
26-MultiAgent_ReSearch_Sys/
├── app.py                 # Streamlit application, theme, sidebar, and navigation
├── research_page.py       # Research configuration, progress UI, and results dashboard
├── pipeline.py            # Five-stage research pipeline, verification parsing, and retry logic
├── agents.py              # Groq models, search/reader agents, writer/verifier/critic chains
├── tools.py               # Tavily search and concurrent webpage scraping
├── pdf_chat_page.py       # PDF Chat page entry point
├── pdf_rag.py             # PDF loading, embeddings, vector index, history, and chat UI
├── summarizer_page.py     # Website/YouTube loading and map-reduce summarization
└── .streamlit/
    └── config.toml        # Dark Streamlit theme
```

## Requirements

The project depends on `streamlit`, `langchain`, `langchain-core`,
`langchain-classic`, `langchain-community`, `langchain-groq`,
`langchain-huggingface`, `langchain-chroma`, `langchain-text-splitters`,
`langchain-tavily`, `sentence-transformers`, `beautifulsoup4`,
`python-dotenv`, `requests`, `rich`, `pypdf`, `validators`, and
`youtube-transcript-api`.

From the repository root, create a virtual environment and install the
required packages:

### uv

``` bash
uv venv .venv
source .venv/bin/activate
uv pip install -r LangChain/requirements.txt
```

### pip

``` bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r LangChain/requirements.txt
```

On Windows PowerShell, activate the environment with:

``` powershell
.venv\Scripts\Activate.ps1
```

## API keys

Create a `.env` file inside `26-MultiAgent_ReSearch_Sys/`:

``` dotenv
TAVILY_API_KEY=your_tavily_api_key
```

Get a Groq API key from the Groq Console. Enter it in the Streamlit
sidebar; it is stored in Streamlit session state and is not written to a
file.

The Groq key is required by the research pipeline, PDF Chat, and
URL/YouTube summarization. The Tavily key is required only by web
search. Never commit real API keys or provider credentials.

## Running the application

From the repository root:

``` bash
streamlit run LangChain/26-MultiAgent_ReSearch_Sys/app.py
```

Or enter the project directory:

``` bash
cd LangChain/26-MultiAgent_ReSearch_Sys
streamlit run app.py
```

The application opens on the **Research Assistant** page. The sidebar
provides page navigation and shared Groq API-key configuration.

### Command-line research

``` bash
python pipeline.py
```

The script prompts for a topic and Groq API key, then prints the final
report and critic feedback.

## Session and state behavior

-   The Groq key is shared across pages through
    `st.session_state.groq_api_key`.
-   Research results and the selected topic remain in session state
    until cleared.
-   Verification output, raw verifier response, and parsing diagnostics
    are retained with the research result.
-   PDF chat history is keyed by session name and the uploaded PDF
    fingerprint.
-   PDF RAG chains are cached as Streamlit session resources.
-   PDF embeddings are cached with `@st.cache_resource`.
-   Summarizer results remain in session state until replaced or the
    session ends.
-   Uploaded PDFs are processed in temporary files and are not
    permanently written to disk by the RAG loader.

## UI and theme

The application uses a dark theme with indigo and cyan accents, wide
Streamlit layout, expanded sidebar navigation, custom
cards/buttons/tabs/alerts/chat styling, and Streamlit status, progress,
metric, expander, and download components.

The theme values are configured in `.streamlit/config.toml`.

## Limitations

-   Scraped webpages are limited to 1,500 characters, so research is
    based on page openings and may miss later sections.
-   Plain HTTP scraping cannot reliably process JavaScript-heavy,
    paywalled, or bot-protected content.
-   A successful source refresh does not prove that usable article text
    was retrieved.
-   The source verifier can only assess the excerpts supplied to it;
    missing or truncated source text can lead to `unable_to_verify`
    results.
-   The verifier's response can be truncated by provider
    completion-token limits. A truncated or empty response may prevent
    claim-level parsing; check raw response and token diagnostics when
    this happens.
-   The critic evaluates the report against the supplied research and
    verification results, not an independent exhaustive review of every
    original webpage.
-   Search, reader, writer, verifier, and critic prompts target concise
    output and can omit information.
-   Search and critic stages share the `openai/gpt-oss-120b` model and
    therefore its provider limits.
-   HTTP 429 retries use fixed three-attempt and 25-second settings.
-   PDF vector stores are in-memory and are not persisted across
    sessions or application restarts.
-   PDF answers depend on OCR-quality text extraction and may fail for
    scanned documents without embedded text.
-   YouTube summarization requires accessible English or Urdu
    transcripts.
-   Website summarization quality depends on extraction support from
    `UnstructuredURLLoader`.
-   Provider model availability, supported parameters, and account
    limits can change without application updates.

## Tech stack

Python, Streamlit, LangChain, Groq, Tavily, Hugging Face embeddings,
Chroma, PyPDF, BeautifulSoup, YouTube transcripts, and Unstructured.

## Repository owner

`heart-throbb`
