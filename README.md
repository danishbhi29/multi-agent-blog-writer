# Multi-Agent Blog Writer

A multi-agent blog writer built with LangGraph and LangChain. It uses the SubQ model via an OpenAI-compatible API and Tavily web search to research, draft, review, and publish markdown blogs with human-in-the-loop approval.

## How it works

```mermaid
flowchart TD
    START([START]) --> news[news_researcher]
    START --> tech[technical_researcher]
    START --> ex[examples_researcher]
    news --> merger[merger]
    tech --> merger
    ex --> merger
    merger --> writer[writer]
    writer --> reviewer[reviewer]
    reviewer -->|REVISE & revisions <= MAX_REVISIONS| writer
    reviewer -->|APPROVED or max revisions reached| human[human_review]
    human -->|Reject with feedback| writer
    human -->|Approve| END([END])
```

- **news_researcher**: Searches for latest news, announcements, trends, and recent numbers.
- **technical_researcher**: Searches for how the topic works, key concepts, tools, frameworks, and limitations.
- **examples_researcher**: Searches for real companies, products, case studies, and real-world use cases.
- **merger**: Combines all three research notes into 8–10 distinct, non-duplicate points with source URLs.
- **writer**: Writes the initial markdown blog draft or revises it based on reviewer/human feedback.
- **reviewer**: Checks structure, clarity, and accuracy, returning `APPROVED` or `REVISE: <feedback>`.
- **human_review**: Pauses the graph with an interrupt so you can approve the draft or reject it with feedback.

## Features

- **Parallel researchers**: Three angle-specific agents run in parallel (fan-out / fan-in) before merging.
- **Reviewer loop**: Automatic quality check with a configurable `MAX_REVISIONS` limit.
- **Human-in-the-loop approval**: Graph pauses at `human_review` for your approval or rewrite feedback.
- **SQLite persistence**: Checkpoints are saved in `checkpoints.db`, so unfinished blogs can be resumed after a restart.
- **Streamlit web UI**: Live node progress with elapsed time, timing summary table, markdown preview, `.md` download, and delete with confirmation.
- **CLI**: Terminal interface (`main.py`) sharing the same `app/service.py` layer.

## Tech stack

- Python
- LangGraph & `langgraph-checkpoint-sqlite`
- LangChain & `langchain-openai` (SubQ via OpenAI-compatible API)
- `langchain-tavily` (Tavily web search)
- Streamlit
- SQLite

## Project structure

```text
multi-agent-blog-writer/
├── main.py                  # CLI entry point
├── streamlit_app.py         # Streamlit web UI entry point
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
├── app/
│   ├── config.py            # Model, timeout, Tavily, and UI constants
│   ├── state.py             # Shared LangGraph State TypedDict
│   ├── llm.py               # ChatOpenAI client configuration
│   ├── tools.py             # TavilySearch tool setup
│   ├── prompts.py           # System and user prompts for all agents
│   ├── graph.py             # LangGraph nodes, edges, and SqliteSaver wiring
│   ├── service.py           # Shared run, resume, list, and delete logic
│   ├── timing.py            # TimingCallback and timed_node wrapper
│   └── agents/
│       ├── researcher.py    # Parallel researcher agent factory
│       ├── merger.py        # Merger node
│       ├── writer.py        # Writer node
│       ├── reviewer.py      # Reviewer node
│       └── human_review.py  # Human-in-the-loop interrupt node
```

## Setup

1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd multi-agent-blog-writer
   ```

2. Create and activate a virtual environment:
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and fill in your API keys:
   - `SUBQ_API_KEY`: Your SubQ API key (from your SubQ account/dashboard).
   - `TAVILY_API_KEY`: Your Tavily API key (from [tavily.com](https://tavily.com)).

## Run

- **Streamlit Web UI:**
  ```bash
  streamlit run streamlit_app.py
  ```
- **CLI:**
  ```bash
  python main.py
  ```

## Human approval and resume

- When the graph reaches `human_review`, it pauses and displays the current draft.
- **Approve**: Completes the run, displays the final blog, and saves it to `blog_output.md` (and lets you download `blog.md` in the UI).
- **Reject**: Enter non-empty feedback; the graph resumes at `writer` to rewrite the draft and pauses at `human_review` again.
- **Resume**: Unfinished runs are stored in `checkpoints.db`. In the CLI, choose a thread number at startup; in the Streamlit sidebar, click **Resume** next to any unfinished blog.

## Configuration

Settings in `app/config.py`:

| Setting | Default | Description |
| --- | --- | --- |
| `MODEL_NAME` | `"subq-savant-1.4"` | Model identifier sent to the API |
| `BASE_URL` | `"https://api.subq.ai/v1"` | OpenAI-compatible API base URL |
| `TEMPERATURE` | `1` | Sampling temperature for the LLM |
| `TIMEOUT` | `150` | Request timeout in seconds |
| `MAX_RETRIES` | `1` | Maximum LLM client retries on failure |
| `MAX_REVISIONS` | `1` | Maximum automatic `reviewer` -> `writer` rewrites |
| `TAVILY_MAX_RESULTS` | `3` | Search results returned per Tavily query |
| `TAVILY_SEARCH_DEPTH` | `"basic"` | Tavily search depth |
| `RESEARCHER_RECURSION_LIMIT` | `10` | Max agent steps per researcher |
| `MERGER_NOTE_MAX_CHARS` | `6000` | Character cap per researcher note before merging |
| `OUTPUT_FILE` | `"blog_output.md"` | Local file where the latest final blog is saved |
| `CHECKPOINT_DB` | `"checkpoints.db"` | SQLite database file for LangGraph checkpoints |
| `TIMING_LOG_FILE` | `"timing.log"` | Log file for node, LLM, and tool timings |

## Performance

A full run usually takes a few minutes depending on model speed. Node durations are shown in the terminal, in the Streamlit UI (`Timings` table), and logged to `timing.log`. The slowest steps are typically `writer` and `merger`.

## Troubleshooting

- **Missing API key error on startup**: Ensure `.env` exists at the project root and defines both `SUBQ_API_KEY` and `TAVILY_API_KEY`.
- **Tool-calling errors**: Verify `MODEL_NAME` supports tool calling and your `SUBQ_API_KEY` is valid.
- **Timeouts**: Increase `TIMEOUT` in `app/config.py` if `merger` or `writer` requests time out.
- **Old test runs in "Unfinished blogs"**: Use the delete button (`🗑`) in the Streamlit sidebar to remove unwanted threads.

## Security

Never commit `.env`, `checkpoints.db`, or `timing.log`. All three are listed in `.gitignore`.
