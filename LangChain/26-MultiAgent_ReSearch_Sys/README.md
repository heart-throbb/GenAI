# AI Research Suite

AI Research Suite is a multi-page Streamlit application that combines web research agents, retrieval-augmented generation over PDFs, and long-content summarization. It is built with LangChain and Groq, with Tavily used for web search.

The application provides three workflows:

1. **Research Assistant** - searches the web, scrapes sources, analyzes evidence, writes a report, and performs a factual critique.
2. **PDF Chat** - indexes uploaded PDF documents and answers questions through conversational retrieval.
3. **URL and YouTube Summarizer** - extracts content from websites or YouTube transcripts and creates a map-reduce summary.

## Application pages

### Research Assistant

The research page accepts a topic and runs a four-stage pipeline:

1. **Search Agent**
   - Uses a LangChain agent and the configured Groq model.
   - Runs up to two Tavily searches.
   - Selects relevant URLs and scrapes up to five unique sources.
   - Preferentially targets academic, institutional, government, and reputable publication sources.
2. **Reader Agent**
   - Receives the extracted content without any scraping tools.
   - Separates findings by source.
   - Extracts titles, findings, statistics, evidence, limitations, and original URLs.
   - Produces concise structured notes, with a prompt limit of approximately 450 words.
3. **Writer Chain**
   - Combines search context with the Reader Agent's analysis.
   - Generates an evidence-based report with an introduction, key findings, analysis, limitations, conclusion, and sources.
   - Uses a prompt limit of approximately 600 words.
4. **Critic Chain**
   - Evaluates the report against the Reader Agent's research.
   - Scores factual quality out of 10.
   - Reports strengths, areas to improve, critical factual issues, and a one-line verdict.

The UI displays live progress for all four stages. Results are organized into tabs for:

- The downloadable final report
- Raw search-agent output
- Scraped source content and original URLs
- Reader Agent analysis
- Critic feedback

The pipeline state includes search results, scraped source records, URLs, reader analysis, the generated report, and critic feedback.

### PDF Chat

The PDF workspace supports one or more uploaded PDF files and separate named chat sessions.

Implemented behavior includes:

- PDF file upload and basic file-size display
- Named sessions that isolate chat history
- A SHA-256 fingerprint of the session name, filenames, and PDF bytes
- Separate cached RAG chains for each session/document set
- PDF text loading with `PyPDFLoader`
- Chunking with a 1,500-character size and 200-character overlap
- Local embeddings from `all-MiniLM-L6-v2`
- In-memory Chroma vector storage
- History-aware standalone-question rewriting
- Context-only answer generation
- Chat history retained during the Streamlit session
- Retrieved document snippets and metadata in an expandable source panel
- A clear-chat action that resets the active session history

The PDF model is `openai/gpt-oss-120b`, with temperature set to `0`. Answers are constrained to retrieved PDF context and are expected to remain concise and under three sentences. If the answer is not in the uploaded documents, the prompt instructs the model to say that it does not know.

PDF page numbers displayed by the UI are converted from zero-based metadata to user-facing page numbers.

### URL and YouTube Summarizer

The summarizer page validates and processes public website or YouTube URLs.

Implemented behavior includes:

- Valid URL validation through `validators`
- Automatic YouTube detection for `youtube.com` and `youtu.be`
- English and Urdu transcript preference for YouTube videos
- Website extraction through `UnstructuredURLLoader`
- A custom browser user-agent and SSL verification for website loading
- Recursive text splitting with 3,000-character chunks and 200-character overlap
- A LangChain map-reduce summarization chain
- Map prompts that extract ideas, facts, arguments, statistics, and examples
- A combine prompt that produces a coherent summary under approximately 300 words
- Chunk count, extracted character count, source type, and generation time
- A downloadable Markdown summary

YouTube summarization depends on transcript availability. A video without accessible or enabled captions cannot be processed.

## LangChain architecture

### Research pipeline

```text
Research topic
      |
      v
Search Agent -> Tavily search -> URL scraping
      |
      v
Reader Agent -> structured research evidence
      |
      v
Writer Chain -> final report
      |
      v
Critic Chain -> score and factual review
```

The configured role-specific Groq models are:

| Role | Model |
| --- | --- |
| Search Agent | `openai/gpt-oss-120b` |
| Reader Agent | `openai/gpt-oss-20b` |
| Writer Chain | `qwen/qwen3.8-27b` |
| Critic Chain | `openai/gpt-oss-120b` |

The writer and critic are LangChain prompt-and-parser chains. The search and reader stages are tool-capable agents, although the reader is intentionally created without tools.

### Retry and rate-limit handling

The research pipeline retries runnable invocations up to three times. A Groq `429` response triggers a 25-second wait before another attempt. Other errors are raised immediately.

The UI renders the pipeline as:

- Waiting
- In progress
- Completed
- Failed

The progress callback updates the Streamlit status and progress bar.

### Web tools

The search tools support:

- `web_search(query)` - returns titles, URLs, and 300-character snippets
- `scrape_url(url)` - scrapes one webpage
- `scrape_urls(urls)` - deduplicates URLs, limits processing to five, and scrapes concurrently

Scraping:

- Uses a 10-second request timeout
- Sends a browser user-agent
- Removes scripts, styles, navigation, footers, headers, sidebars, and other non-content elements
- Limits extracted text to 1,500 characters per URL
- Returns a title, original URL, and extracted content
- Converts individual URL failures into readable error strings instead of stopping the whole batch

## Project structure

```text
26-MultiAgent_ReSearch_Sys/
├── app.py                 # Streamlit application, theme, sidebar, and navigation
├── research_page.py       # Research configuration, progress UI, and results dashboard
├── pipeline.py            # Four-stage research pipeline and retry logic
├── agents.py              # Groq models, search/reader agents, writer/critic chains
├── tools.py               # Tavily search and concurrent webpage scraping
├── pdf_chat_page.py       # PDF Chat page entry point
├── pdf_rag.py             # PDF loading, embeddings, vector index, history, and chat UI
├── summarizer_page.py     # Website/YouTube loading and map-reduce summarization
└── .streamlit/
    └── config.toml        # Dark Streamlit theme
```

## Requirements

The project depends on these integrations and libraries:

- `streamlit`
- `langchain`
- `langchain-core`
- `langchain-classic`
- `langchain-community`
- `langchain-groq`
- `langchain-huggingface`
- `langchain-chroma`
- `langchain-text-splitters`
- `langchain-tavily`
- `sentence-transformers`
- `beautifulsoup4`
- `python-dotenv`
- `requests`
- `rich`
- `pypdf`
- `validators`
- `youtube-transcript-api`

From the repository root, create a virtual environment and install the required packages:

### uv

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -r LangChain/requirements.txt
```

### pip

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r LangChain/requirements.txt
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

## API keys

Create a `.env` file inside `26-MultiAgent_ReSearch_Sys/`:

```dotenv
TAVILY_API_KEY=your_tavily_api_key
```

Get a Groq API key from the Groq Console. Enter it in the Streamlit sidebar; it is stored in Streamlit session state and is not written to a file.

The Groq key is required by:

- The research pipeline
- PDF Chat
- URL and YouTube summarization

The Tavily key is required only by web search.

Never commit real API keys or provider credentials.

## Running the application

From the repository root:

```bash
streamlit run LangChain/26-MultiAgent_ReSearch_Sys/app.py
```

Or enter the project directory:

```bash
cd LangChain/26-MultiAgent_ReSearch_Sys
streamlit run app.py
```

The application opens on the **Research Assistant** page. The sidebar provides page navigation and shared Groq API-key configuration.

### Command-line research

The research pipeline can also run without Streamlit:

```bash
python pipeline.py
```

The script prompts for a topic and Groq API key, then prints the final report and critic feedback.

## Session and state behavior

- The Groq key is shared across pages through `st.session_state.groq_api_key`.
- Research results and the selected topic remain in session state until cleared.
- PDF chat history is keyed by session name and the uploaded PDF fingerprint.
- PDF RAG chains are cached as Streamlit session resources.
- PDF embeddings are cached with `@st.cache_resource`.
- Summarizer results remain in session state until replaced or the session ends.
- Uploaded PDFs are processed in temporary files and are not permanently written to disk by the RAG loader.

## UI and theme

The application uses:

- A dark theme with indigo and cyan accents
- Wide Streamlit layout
- Expanded sidebar navigation
- Custom cards, buttons, tabs, alerts, and chat styling
- Streamlit status, progress, metric, expander, and download components

The theme values are configured in `.streamlit/config.toml`.

## Limitations

- Scraped webpages are limited to 1,500 characters, so research is based on page openings and may miss later sections.
- Plain HTTP scraping cannot reliably process JavaScript-heavy or paywalled content.
- The critic evaluates the report against Reader Agent notes, not original webpages.
- Search, reader, writer, and critic prompts target concise output and can omit information.
- Search and critic stages share the `openai/gpt-oss-120b` model and therefore its provider limits.
- HTTP 429 retries use fixed three-attempt and 25-second settings.
- PDF vector stores are in-memory and are not persisted across sessions or application restarts.
- PDF answers depend on OCR-quality text extraction and may fail for scanned documents without embedded text.
- YouTube summarization requires accessible English or Urdu transcripts.
- Website summarization quality depends on extraction support from `UnstructuredURLLoader`.
- Provider model availability and account limits can change without application updates.

## Tech stack

Python, Streamlit, LangChain, Groq, Tavily, Hugging Face embeddings, Chroma, PyPDF, BeautifulSoup, YouTube transcripts, and Unstructured.

## Repository owner

`heart-throbb`
