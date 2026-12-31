import json
import threading
from pathlib import Path
from uuid import uuid4

import gradio as gr

from orchestrator import run_research
from session_store import create_session


busy_sessions = set()
busy_lock = threading.Lock()


def read_log(log_path):
    with Path(log_path).open(encoding="utf-8") as file:
        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def summarize_usage(events):
    responses = {}

    for event in events:
        data = event.get("data") or {}
        response = data.get("model_response")

        if response and response.get("id"):
            responses[response["id"]] = response

    usages = [
        response["usage"]
        for response in responses.values()
        if response.get("usage")
    ]

    if not usages:
        return {
            "input_tokens": None,
            "output_tokens": None,
            "note": "Token usage is unavailable.",
        }

    return {
        "input_tokens": sum(
            usage.get("input_tokens") or 0
            for usage in usages
        ),
        "output_tokens": sum(
            usage.get("output_tokens") or 0
            for usage in usages
        ),
        "model_responses": len(responses),
    }


def begin_research(question, session_id):
    question = (question or "").strip()

    if not 10 <= len(question) <= 2000:
        raise gr.Error(
            "Please enter a research question of 10 to 2000 characters."
        )

    session_id = session_id or uuid4().hex

    with busy_lock:
        if session_id in busy_sessions:
            raise gr.Error("Research is already running. Please wait.")

        busy_sessions.add(session_id)

    return (
        session_id,
        (
            "**Research is running.** Please wait for completion. "
            "The report and email preview may take several minutes."
        ),
        gr.update(interactive=False),
        gr.update(interactive=False),
        gr.update(interactive=False),
    )


async def start_research(question, session_id):
    try:
        result = await run_research(
            question,
            session_id=session_id,
        )

        warnings = list(result["warnings"])
        events = []
        log_download = None

        try:
            events = read_log(result["log_path"])
            log_download = result["log_path"]
        except Exception:
            warnings.append(
                "The report is available, but its log could not be loaded."
            )

        history = []

        try:
            session = create_session(result["session_id"])
            history = await session.get_items()
        except Exception:
            warnings.append("Session history could not be displayed.")

        source_links = "\n\n".join(
            f"- [{source['title']}]({source['url']})"
            for source in result["sources"]
        )

        if not source_links:
            source_links = "No cited source URLs were returned."

        metrics = {
            "run_id": result["run_id"],
            "session_id": result["session_id"],
            "duration_seconds": result["duration_seconds"],
            "saved_history_items": result["history_items"],
            "status": result["status"],
            **summarize_usage(events),
        }

        status = (
            "**Research completed.** "
            f"Duration: {result['duration_seconds']} seconds.\n\n"
            "Open the Report tab to read the results. "
            "[Open OpenAI Traces](https://platform.openai.com/traces)"
        )

        if warnings:
            status += "\n\n**Warnings:**\n\n"
            status += "\n".join(
                f"- {warning}" for warning in warnings
            )

        return (
            result["session_id"],
            status,
            result["report"],
            source_links,
            result["plan"],
            result["analysis"],
            result["email_preview"],
            metrics,
            events,
            history,
            log_download,
        )

    except Exception as error:
        return (
            session_id,
            (
                f"**Research failed: {type(error).__name__}.** "
                "Check the terminal and local logs. "
                "Any earlier results shown below have been retained."
            ),
            *[gr.skip() for _ in range(9)],
        )

    finally:
        with busy_lock:
            busy_sessions.discard(session_id)


def unlock_controls():
    return (
        gr.update(interactive=True),
        gr.update(interactive=True),
        gr.update(interactive=True),
    )


def new_session(session_id):
    with busy_lock:
        if session_id in busy_sessions:
            raise gr.Error(
                "Please wait until the current research finishes."
            )

    return (
        "",
        uuid4().hex,
        "New session started. Enter a research question.",
        "",
        "",
        {},
        "",
        "",
        {},
        [],
        [],
        None,
    )


with gr.Blocks(title="ResearchMate") as demo:
    session_state = gr.State(value=lambda: uuid4().hex)

    gr.Markdown(
        "# ResearchMate\n"
        "Ask a research question, explore the evidence, "
        "and review a structured report."
    )

    question_box = gr.Textbox(
        label="Research question",
        placeholder="How do AI agents help software development?",
        lines=3,
    )

    with gr.Row():
        start_button = gr.Button(
            "Start Research",
            variant="primary",
        )
        new_button = gr.Button("New Session")

    status_box = gr.Markdown("Ready.")

    with gr.Tabs():
        with gr.Tab("Report"):
            report_box = gr.Markdown()

        with gr.Tab("Sources"):
            sources_box = gr.Markdown()

        with gr.Tab("Research Plan"):
            plan_box = gr.JSON(label="Planner output")

        with gr.Tab("Analysis"):
            analysis_box = gr.Markdown()

        with gr.Tab("Email Preview"):
            gr.Markdown("Preview only. No email is sent.")
            email_box = gr.Textbox(
                label="Prepared email",
                lines=20,
                interactive=False,
            )

        with gr.Tab("Execution"):
            metrics_box = gr.JSON(
                label="Duration and available token usage"
            )
            trace_box = gr.JSON(
                label="Execution events and application logs"
            )
            log_file = gr.File(
                label="Download this run's log",
                interactive=False,
            )

        with gr.Tab("Session History"):
            history_box = gr.JSON(
                label="Saved Planner conversation"
            )

    outputs = [
        session_state,
        status_box,
        report_box,
        sources_box,
        plan_box,
        analysis_box,
        email_box,
        metrics_box,
        trace_box,
        history_box,
        log_file,
    ]

    start_event = start_button.click(
        fn=begin_research,
        inputs=[question_box, session_state],
        outputs=[
            session_state,
            status_box,
            start_button,
            new_button,
            question_box,
        ],
        queue=False,
    )

    research_event = start_event.success(
        fn=start_research,
        inputs=[question_box, session_state],
        outputs=outputs,
        concurrency_limit=1,
    )

    research_event.then(
        fn=unlock_controls,
        inputs=[],
        outputs=[
            start_button,
            new_button,
            question_box,
        ],
        queue=False,
    )

    new_button.click(
        fn=new_session,
        inputs=[session_state],
        outputs=[question_box, *outputs],
        queue=False,
    )


if __name__ == "__main__":
    demo.queue().launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
    )