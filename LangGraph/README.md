# LangGraph Learning Lab

A practical collection of LangGraph notebooks and a LangGraph Studio application demonstrating how to build stateful, observable AI workflows.

The examples progress from a basic graph-based chatbot to tool-calling agents, persistent memory, streaming, human approvals, LangSmith debugging, and supervised multi-agent systems.

## Learning path

| Folder | Topic | Implemented concepts |
| --- | --- | --- |
| [`1-SimpleLLM/`](./1-SimpleLLM/) | Basic graph chatbot | `StateGraph`, typed state, message reducers, nodes, edges, graph compilation |
| [`2-LLM+Tools/`](./2-LLM+Tools/) | Chatbot with tools | Tool binding, `ToolNode`, `tools_condition`, ReAct-style execution, Tavily web search |
| [`3-LLM_with_Memory/`](./3-LLM_with_Memory/) | Conversational memory | Thread-based checkpoints, `MemorySaver`, tool-using memory graph |
| [`4-Streaming_Techniques/`](./4-Streaming_Techniques/) | Graph streaming | Synchronous and asynchronous streaming, `values`, `updates`, and token streaming |
| [`5-Human_IN_Loop/`](./5-Human_IN_Loop/) | Human in the loop | Graph interrupts, human review, `Command(resume=...)`, checkpointed continuation |
| [`6-Debugging_Ways/`](./6-Debugging_Ways/) | Debugging and tracing | LangSmith tracing, tool-call graph, LangGraph Studio configuration |
| [`7-Multi_AI_Agents_Architecture/`](./7-Multi_AI_Agents_Architecture/) | Multi-agent workflows | Specialized agents, routing, shared state, memory, researcher/writer/supervisor patterns |

## Repository structure

```text
LangGraph/
├── 1-SimpleLLM/
│   └── 1-SImp_LLM.ipynb
├── 2-LLM+Tools/
│   └── 1-LLM_with_Tools.ipynb
├── 3-LLM_with_Memory/
│   └── 1-Memory_LLM.ipynb
├── 4-Streaming_Techniques/
│   └── 1-Streaming_Techniques.ipynb
├── 5-Human_IN_Loop/
│   └── 1-Human_in_Loop.ipynb
├── 6-Debugging_Ways/
│   ├── 1-LangSmith.ipynb
│   ├── agent.py
│   └── langgraph.json
├── 7-Multi_AI_Agents_Architecture/
│   ├── 1-Simple.ipynb
│   └── 2-Supervise.ipynb
└── README.md
```

## Topics covered

### 1. Basic LangGraph chatbot

The introductory notebook builds a graph whose state stores chat messages. It demonstrates:

- Defining state with `TypedDict`
- Appending messages with `add_messages`
- Adding model and graph nodes
- Connecting nodes with `START` and `END`
- Compiling and invoking a graph
- Visualizing the compiled graph

### 2. Tools and ReAct-style agents

The tools notebook adds web search and tool execution to a chatbot graph.

It demonstrates:

- Binding tools to a chat model
- Routing model output through `tools_condition`
- Executing tools with `ToolNode`
- Returning tool results to the model
- Building a loop between the model and tools
- Using Tavily for web search

This folder provides an introductory ReAct-style agent implementation using the LangGraph Graph API.

### 3. Memory

The memory notebook introduces persistent conversation state within a thread.

It demonstrates:

- `MemorySaver` checkpoint storage
- Conversation isolation using `thread_id`
- Reusing context across graph invocations
- Combining memory with tool-calling behavior
- Continuing a conversation after a completed graph run

In-memory checkpoints are suitable for learning and local development. They are not durable across application restarts.

### 4. Streaming

The streaming notebook compares graph streaming modes and output styles.

It demonstrates:

- Synchronous streaming with `.stream()`
- Asynchronous streaming with `.astream()`
- Streaming full state with `stream_mode="values"`
- Streaming state changes with `stream_mode="updates"`
- Streaming model token events
- Monitoring execution with Rich-formatted terminal output

These techniques support progress indicators, incremental UI updates, and debugging graph execution.

### 5. Human in the loop

The human-in-the-loop notebook pauses execution before or during tool use so a person can approve, modify, or provide additional input.

It demonstrates:

- Pausing a graph with `interrupt(...)`
- Returning a human-readable pause request
- Configuring an invocation with a thread ID
- Resuming execution with `Command(resume=...)`
- Preserving graph state through `MemorySaver`
- Continuing the flow after human input
- Streaming state while the graph is paused and resumed

### 6. Debugging and LangSmith

The debugging example is runnable both as a notebook and through LangGraph tooling.

It demonstrates:

- A tool-calling graph for arithmetic
- `LangSmith` tracing configuration
- Structured environment-variable setup
- Exporting a compiled graph with `langgraph.json`
- Defining a graph entry point for LangGraph Studio or CLI tooling

The LangGraph Studio configuration exposes `tool_agent` from [`agent.py`](./6-Debugging_Ways/agent.py):

```json
{
  "tool_agent": "./agent.py:tool_agent"
}
```

### 7. Multi-agent architectures

The final section contains two notebook examples.

The simple architecture demonstrates:

- Multiple specialized agents
- Shared typed graph state
- A researcher and writer workflow
- Web search and summary tools
- Conditional routing between agents
- In-memory state persistence

The supervised architecture demonstrates:

- A supervisor agent that assigns work
- Separate research and analysis roles
- Routing by a supervisor decision
- A return-to-supervisor loop
- Terminal-state detection
- Shared message and task state
- Timestamped and structured multi-agent updates

## Core graph concepts

Examples across this folder use the following LangGraph building blocks:

- `StateGraph` - defines and compiles an agent workflow
- `START` and `END` - define graph entry and exit behavior
- `TypedDict` - describes typed state
- `Annotated` - applies state reducers and metadata
- `add_messages` - combines message lists without dropping existing history
- `ToolNode` - executes LangChain tools
- `tools_condition` - routes tool calls or normal model responses
- `MemorySaver` - stores in-memory checkpoints
- `interrupt` - pauses execution for human input
- `Command` - resumes or redirects a paused graph
- `MemorySaver` and thread IDs - isolate and restore conversations

## Requirements

Run the examples from the repository root. A virtual environment is recommended:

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

Activate the environment from PowerShell on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

The LangGraph notebooks primarily require:

- `langgraph`
- `langchain`
- `langchain-core`
- `langchain-groq`
- `langchain-tavily`
- `python-dotenv`
- `ipykernel`
- `langsmith`
- `rich`

Install additional notebook packages only when a specific example imports them.

## Environment variables

Create a `.env` file in the repository root or in the environment used to launch LangGraph.

```dotenv
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=LangGraph-Learning
```

Variable usage:

- `GROQ_API_KEY` - Groq chat model access
- `TAVILY_API_KEY` - web search tools
- `LANGCHAIN_API_KEY` - LangSmith authentication
- `LANGCHAIN_TRACING_V2` - enables LangSmith tracing
- `LANGCHAIN_PROJECT` - selects the LangSmith project

For compatibility with the debugging example, `agent.py` also reads:

- `LANGCHAIN_API_KEY`
- `LANGSMITH_TRACING`
- `LANGSMITH_PROJECT`

Never commit API keys or provider credentials.

## Running the notebooks

Open this folder in VS Code or Jupyter:

```bash
jupyter lab LangGraph
```

Select the Python kernel associated with the virtual environment, then run a notebook from the folder at the start of the learning path.

Because each notebook is a standalone learning example:

- Start with `1-SimpleLLM`
- Continue through tools, memory, streaming, and human control
- Run the LangSmith notebook after configuring tracing
- Finish with the multi-agent examples

## Running the LangGraph debugging agent

The debugging folder includes a LangGraph configuration suitable for the LangGraph CLI or Studio.

From the repository root:

```bash
langgraph dev --config LangGraph/6-Debugging_Ways/langgraph.json
```

Alternatively, enter the configuration directory:

```bash
cd LangGraph/6-Debugging_Ways
langgraph dev
```

The configuration expects the environment file at `LangGraph/.env` through the `../../../.env` path resolution used by `langgraph.json`. From the repository layout, keep provider keys available to the launched application.

## Recommended execution order

1. Basic state and graph flow
2. Tool calls and tool routing
3. Checkpoints and conversation memory
4. Synchronous and asynchronous streaming
5. Interrupt and resume workflows
6. LangSmith tracing and Studio debugging
7. Simple and supervised multi-agent systems

## Model and provider notes

The notebooks use Groq chat models, including model IDs such as `openai/gpt-oss-20b`. Some examples also use Tavily search. Model availability and provider limits can change, so update model names or provider configuration if an existing example reports that a model is unavailable.

The implementations are learning examples rather than production services. Several use in-memory checkpoints and assume local notebook execution.

## Limitations

- `MemorySaver` is process-local and does not persist conversations after restart
- Notebook state is not designed for concurrent production requests
- Human-in-the-loop examples require a resumable thread configuration
- Tavily search requires a valid API key and available account quota
- Streaming behavior depends on model and provider support
- LangSmith tracing requires valid credentials and project configuration
- Multi-agent examples may make repeated model calls and can increase provider usage

## Tech stack

Python, LangGraph, LangChain, Groq, Tavily, LangSmith, Jupyter, and Rich.

## Repository owner

`heart-throbb`
