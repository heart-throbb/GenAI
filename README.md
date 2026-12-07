# Generative AI Learning Workspace

A structured collection of practical notebooks and applications covering LangChain, LangGraph, retrieval-augmented generation, vector databases, model integrations, tools, agents, and observability.

This repository is designed for learning and experimentation. The examples demonstrate concepts through runnable Python applications and Jupyter notebooks rather than as one unified production package.

## Repository areas

| Area | Description |
| --- | --- |
| [`LangChain/`](./LangChain/) | A 26-part learning path covering ingestion, text splitting, embeddings, vector databases, LCEL, chat applications, RAG, summarization, SQL, tools, agents, CrewAI, GraphRAG, and a multi-agent research suite. |
| [`LangGraph/`](./LangGraph/) | Graph-based agents covering state, tools, memory, streaming, human-in-the-loop execution, LangSmith tracing, LangGraph Studio, and multi-agent supervision. |

## What this repository demonstrates

- Data loading and preparation for LLM applications
- Recursive, character, HTML, and JSON text splitting
- OpenAI, Ollama, Groq, Hugging Face, and NVIDIA model integrations
- Hugging Face and provider-based embeddings
- FAISS, Chroma, Pinecone, and Neo4j vector retrieval
- LangChain Expression Language and runnable composition
- Conversational memory and history-aware retrieval
- Retrieval-augmented generation over PDFs and databases
- Web search, scraping, tools, and autonomous agents
- CrewAI and LangGraph multi-agent architectures
- Human approval and resumable graph workflows
- Map-reduce and refine summarization strategies
- LangSmith tracing and LangGraph debugging
- Streamlit applications for RAG and research workflows

## Repository structure

```text
.
├── LangChain/
│   ├── 1-DataIngestion/
│   ├── 2-DataTransformer/
│   ├── 3-Embeddings/
│   ├── 4-VectorDB's/
│   ├── 5-Runnables/
│   ├── 6-OpenAI--LangChain/
│   ├── 7-Ollama--LangChain/
│   ├── 8-Groq--SimpleLLM--LCEL/
│   ├── 9-Chatbot_with_Conv._History/
│   ├── 10-Chat_with_Retrievers/
│   ├── 11-Conv_Q&A_Chatbot+History/
│   ├── 12-Chatbots/
│   ├── 13-Groq/
│   ├── 14-RAG_Pdf_Conv_Q&A_History/
│   ├── 15-SearchEngine -- Tools&Agents/
│   ├── 16-Chat_SQL/
│   ├── 17-Text_Summarization/
│   ├── 18-YT_Vid_&_WebSite_Content_Summarization/
│   ├── 19-Maths_Prob_Solver/
│   ├── 20-HuggingFace-With+Langchain/
│   ├── 21-CodeAssistant+CodeLama/
│   ├── 22-NvidiaNIM/
│   ├── 23-CrewAI_MultiAgents/
│   ├── 24-Hybrid_Search/
│   ├── 25-GraphDB/
│   ├── 26-MultiAgent_ReSearch_Sys/
│   ├── README.md
│   └── requirements.txt
├── LangGraph/
│   ├── 1-SimpleLLM/
│   ├── 2-LLM+Tools/
│   ├── 3-LLM_with_Memory/
│   ├── 4-Streaming_Techniques/
│   ├── 5-Human_IN_Loop/
│   ├── 6-Debugging_Ways/
│   ├── 7-Multi_AI_Agents_Architecture/
│   └── README.md
└── README.md
```

## Recommended learning paths

### LangChain

Start with the [LangChain guide](./LangChain/README.md).

1. Data ingestion and transformation
2. Embeddings and vector databases
3. Runnables and LCEL
4. Model-provider integrations
5. Conversation history and retrievers
6. PDF RAG and conversational applications
7. Search, tools, SQL, and agents
8. Summarization and graph-based retrieval
9. Multi-agent and crew workflows

### LangGraph

Continue with the [LangGraph guide](./LangGraph/README.md).

1. Basic `StateGraph` chatbot
2. Tool binding and conditional routing
3. Thread-based memory
4. Synchronous and asynchronous streaming
5. Interrupt and resume workflows
6. LangSmith tracing and Studio debugging
7. Simple and supervised multi-agent architectures

### Application examples

The repository contains several ready-to-explore applications, including:

- Groq and Ollama chatbots
- PDF conversational RAG
- SQL database chat
- Search-engine agents
- Math problem solving
- YouTube and website summarization
- NVIDIA NIM streaming
- CrewAI multi-agent workflows
- A Streamlit multi-agent research suite

## Environment setup

Python 3.10 or newer is recommended. Create an isolated environment before installing dependencies.

### Option 1: uv

[`uv`](https://docs.astral.sh/uv/getting-started/installation/) is the recommended package manager for this workspace.

```bash
uv venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the shared LangChain dependencies:

```bash
uv pip install -r LangChain/requirements.txt
```

### Option 2: pip

```bash
python -m venv .venv
```

Activate the environment using the platform-specific command above, then install:

```bash
python -m pip install -r LangChain/requirements.txt
```

## API keys and environment variables

Provider credentials should be exported as environment variables in the shell.

```bash
export GROQ_API_KEY="your_groq_api_key"
export TAVILY_API_KEY="your_tavily_api_key"
export HUGGINGFACEHUB_API_TOKEN="your_hugging_face_token"
export LANGCHAIN_API_KEY="your_langsmith_api_key"
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_PROJECT="Generative-AI-Learning"
```

Not every variable is required for every example. Check the notebook or application imports before configuring external services.

Security requirements:

- Never commit API keys, database passwords, or access tokens.
- Do not use real credentials in source code or notebook outputs.
- Rotate a credential immediately if it is exposed in logs or Git history.

## Running examples

Most notebooks can be opened in Jupyter or VS Code:

```bash
jupyter lab
```

Select the virtual environment as the notebook kernel and run each notebook independently. Working-directory-sensitive examples should be run from their own project folder.

Streamlit applications can be launched from the repository root. For example:

```bash
streamlit run LangChain/26-MultiAgent_ReSearch_Sys/app.py
```

The LangGraph debugging graph can be started from:

```bash
langgraph dev --config LangGraph/6-Debugging_Ways/langgraph.json
```

Additional setup may be required for Ollama, Groq, NVIDIA NIM, Pinecone, Tavily, LangSmith, or CrewAI.

## External services

Examples may require one or more of the following:

| Service | Typical use |
| --- | --- |
| OpenAI | Chat models and embeddings |
| Groq | Fast chat-model inference |
| Ollama | Local model inference |
| Hugging Face | Embeddings and model hosting |
| NVIDIA NIM | NVIDIA-hosted model endpoints |
| Tavily | Web search |
| LangSmith | Tracing and graph observability |
| FAISS/Chroma | Local vector search |
| Pinecone | Managed vector search |
| SQL/SQLite | Natural-language database interaction |

Dependency and service requirements are intentionally kept independent because the examples do not represent a single deployable application.

## Notes

- Each notebook or application is an independent learning example.
- Provider APIs and model names evolve over time and may require updates.
- Some examples use in-memory state or generated database/vector-store files.
- Use the smallest relevant environment and dependency set for the example being studied.
- Review notebook outputs before sharing them because they may contain API responses, local paths, or sensitive context.

## Repository status

This repository is an evolving educational workspace, not a production-ready Python library or deployed platform. It is intended to support learning, experimentation, code reference, and prototype development.

## Repository owner

`heart-throbb`
