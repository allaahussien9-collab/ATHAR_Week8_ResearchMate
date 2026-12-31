# ResearchMate — ATHAR Week 8

A multi-agent research assistant built with Python, OpenAI Agents SDK, and Gradio.

ResearchMate plans a research question, searches the web, analyzes findings, writes a structured report, and prepares an email preview.

## Current Status

The core workflow is implemented and has been tested locally.

Remaining assignment work includes:
- An additional agent-as-tool or handoff example.
- Completion and documentation of the required testing scenarios.
- Hugging Face Spaces deployment.
- Submission screenshots, sample output, execution logs, and demonstration.

## Agent Architecture

| Agent | Responsibility |
|---|---|
| Research Planner | Creates a Pydantic research plan containing 2–3 tasks |
| Web Researcher | Searches the web and collects findings with cited source URLs |
| Research Analyst | Compares findings and identifies uncertainty and evidence gaps |
| Report Writer | Produces structured report sections |
| Email Agent | Uses a function tool to prepare an email preview without sending |

The workflow uses code-based orchestration:

1. Create a research plan.
2. Run research tasks concurrently using `asyncio.gather`.
3. Analyze the collected findings.
4. Generate the report.
5. Prepare an email preview.

Failed research tasks are recorded. The workflow can continue with partial findings; if all research tasks fail, report generation stops.

## Features

- OpenAI hosted web search
- Pydantic models for plans, tasks, findings, and report sections
- Parallel research tasks
- SQLite-backed Planner conversation history
- OpenAI SDK tracing
- Local JSONL execution logs
- Available token usage and duration display
- Gradio interface with report, sources, analysis, email, and execution tabs
- Input length validation
- Local recovery of completed reports from logs

## Requirements

- Python 3.10 or newer
- An OpenAI API key with access to the configured model and web search
- Internet access

The development environment uses Python 3.13.12.
API and web search usage may incur charges.

## Setup on Windows PowerShell

Clone the repository:

```powershell
git clone https://github.com/allaahussien9-collab/ATHAR_Week8_ResearchMate.git
cd ATHAR_Week8_ResearchMate
```

Create a virtual environment:

```powershell
py -m venv .venv
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder with your own API key:

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
```

Do not commit your real `.env` file.

## Run the Application

```powershell
.\.venv\Scripts\python.exe app.py
```

Open:

http://127.0.0.1:7860

Keep the terminal running while using the application.

Enter a research question and click **Start Research** once.
Controls are disabled during execution.

Use the same open browser session for follow-up questions.
**New Session** starts a separate conversation.

Planner history is stored in a local SQLite database.
The UI session identifier is held in Gradio session state; refreshing
the page may start a new UI session even though the database remains.

## Example Research Questions

- How do AI agents help software development?
- Compare Django and FastAPI for building AI-powered web applications.
- Compare retrieval-augmented generation and fine-tuning for university FAQ assistants.

For a follow-up in the same session, try:

> Focus the previous research on testing and debugging limitations.

## Tracing and Logs

Each research run has a trace ID.

OpenAI trace viewer:

https://platform.openai.com/traces

Local execution logs are saved under:

```text
logs/<trace_id>.jsonl
```

The application records SDK events, timestamps, available operation durations,
errors, model response data, and available token usage.

The Execution tab displays the current run's log and provides a download.

Logs and session data contain research and conversation content.
They are excluded from Git.

## Inspect the Latest Local Log

```powershell
.\.venv\Scripts\python.exe check_logs.py
```

This reads existing logs without starting a new API request.

## Recover a Completed Local Report

```powershell
.\.venv\Scripts\python.exe recover_report.py
```

The script searches local logs for the latest completed research result
and saves the report and email preview under:

```text
data/recovered/
```

Recovery does not make API requests.

## Project Files

| File | Purpose |
|---|---|
| `app.py` | Gradio interface |
| `orchestrator.py` | Research workflow and report formatting |
| `schemas.py` | Research plan, task, finding, and source models |
| `planner.py` | Research Planner agent |
| `researcher.py` | Web Researcher agent and citation extraction |
| `analyst.py` | Research Analyst agent |
| `writer.py` | Report models and Report Writer agent |
| `email_agent.py` | Email Agent and preview function tool |
| `session_store.py` | Persistent SQLite sessions |
| `run_logging.py` | Local SDK trace processor |
| `trace_run.py` | Command-line workflow entry point |
| `check_logs.py` | Local log inspection |
| `recover_report.py` | Completed report recovery |
| `test_agent.py` | Initial API smoke-test script |

Running `test_agent.py`, `planner.py`, `researcher.py`, or `trace_run.py`
directly makes API requests.

## Limitations

- Reports summarize retrieved evidence and are not independently verified.
- A citation does not guarantee that every associated claim is supported.
- Search results may contain vendor claims, incomplete evidence, or conflicts.
- Email delivery is not configured; the application generates previews only.
- SQLite persistence depends on the availability of the underlying local disk.
- The current launch configuration is for local use; hosted deployment is pending.

## Author

Alaa Hussien Ahmed

Developed for the ATHAR Initiative — Week 8.