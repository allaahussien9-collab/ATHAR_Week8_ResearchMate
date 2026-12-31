import asyncio
import time

from agents import trace
from agents.tracing import add_trace_processor

from analyst import analyze_findings
from email_agent import prepare_email
from planner import create_research_plan
from researcher import research_task
from run_logging import LocalTraceLogger
from session_store import create_session
from writer import write_report


logger = LocalTraceLogger()
add_trace_processor(logger)


def collect_sources(findings):
    sources = []
    seen_urls = set()

    for finding in findings:
        for source in finding.sources:
            if source.url not in seen_urls:
                sources.append(source.model_dump())
                seen_urls.add(source.url)

    return sources


def format_report(report, sources):
    parts = [
        f"# {report.title}",
        "## Introduction",
        report.introduction,
    ]

    for section in report.sections:
        parts.extend([
            f"## {section.heading}",
            section.content,
        ])

    parts.extend([
        "## Limitations",
        report.limitations,
        "## Conclusion",
        report.conclusion,
        "## References",
    ])

    if sources:
        for number, source in enumerate(sources, start=1):
            parts.append(
                f"{number}. [{source['title']}]({source['url']})"
            )
    else:
        parts.append("No cited source URLs were returned.")

    return "\n\n".join(parts)


async def run_research(
    question: str,
    session_id: str | None = None,
) -> dict:
    question = question.strip()

    if not 10 <= len(question) <= 2000:
        raise ValueError(
            "Research question must contain 10 to 2000 characters."
        )

    session = create_session(session_id)
    started = time.perf_counter()

    with trace(
        "ResearchMate Research Workflow",
        group_id=session.session_id,
    ) as workflow_trace:
        run_id = workflow_trace.trace_id
        warnings = []

        logger.record(
            run_id,
            "research_requested",
            {
                "question": question,
                "session_id": session.session_id,
            },
        )

        try:
            print("Creating research plan...")

            plan = await create_research_plan(
                question,
                session=session,
            )

            effective_question = plan.question

            print(
                f"Starting {len(plan.tasks)} research tasks "
                "in parallel..."
            )

            results = await asyncio.gather(
                *(research_task(task) for task in plan.tasks),
                return_exceptions=True,
            )

            findings = []
            failed_task_ids = []

            for task, result in zip(plan.tasks, results):
                if isinstance(result, BaseException):
                    failed_task_ids.append(task.task_id)

                    warnings.append(
                        f"Task {task.task_id} failed: "
                        f"{type(result).__name__}"
                    )

                    logger.record(
                        run_id,
                        "research_task_failed",
                        {
                            "task_id": task.task_id,
                            "error_type": type(result).__name__,
                            "message": str(result),
                        },
                    )
                    continue

                findings.append(result)

                if not result.sources:
                    warnings.append(
                        f"Task {task.task_id} returned no cited sources."
                    )

            if not findings:
                raise RuntimeError(
                    "All research tasks failed. No report was generated."
                )

            print("Analyzing findings...")

            analysis = await analyze_findings(
                effective_question,
                findings,
                failed_task_ids,
            )

            print("Writing report...")

            report = await write_report(
                effective_question,
                findings,
                analysis,
                failed_task_ids,
            )

            sources = collect_sources(findings)

            print("Preparing email preview...")

            try:
                email_preview = await prepare_email(
                    report,
                    findings,
                )

            except Exception as error:
                email_preview = (
                    "Email preview could not be generated. "
                    "The research report is still available."
                )

                warnings.append(
                    f"Email preview failed: {type(error).__name__}"
                )

                logger.record(
                    run_id,
                    "email_preview_failed",
                    {
                        "error_type": type(error).__name__,
                        "message": str(error),
                    },
                )

            history = await session.get_items()

            output = {
                "run_id": run_id,
                "session_id": session.session_id,
                "question": effective_question,
                "plan": plan.model_dump(),
                "findings": [
                    finding.model_dump() for finding in findings
                ],
                "analysis": analysis,
                "report": format_report(report, sources),
                "report_data": report.model_dump(),
                "sources": sources,
                "email_preview": email_preview,
                "warnings": warnings,
                "history_items": len(history),
                "failed_task_ids": failed_task_ids,
                "status": "partial" if warnings else "success",
            }

            logger.record(
                run_id,
                "research_completed",
                output,
            )

        except Exception as error:
            logger.record(
                run_id,
                "application_error",
                {
                    "error_type": type(error).__name__,
                    "message": str(error),
                },
            )
            raise

    output["duration_seconds"] = round(
        time.perf_counter() - started,
        2,
    )
    output["log_path"] = str(
        logger.log_dir / f"{run_id}.jsonl"
    )

    logger.record(
        run_id,
        "workflow_summary",
        {
            "status": output["status"],
            "duration_seconds": output["duration_seconds"],
        },
    )

    return output


async def main():
    result = await run_research(
        "How do AI agents help software development?"
    )

    print(result["report"])
    print("\n--- EMAIL PREVIEW ---\n")
    print(result["email_preview"])

    print(f"\nSession ID: {result['session_id']}")
    print(f"Run ID: {result['run_id']}")
    print(f"Saved history items: {result['history_items']}")
    print(f"Total duration: {result['duration_seconds']} seconds")
    print(f"Local log file: {result['log_path']}")

    for warning in result["warnings"]:
        print(f"Warning: {warning}")


if __name__ == "__main__":
    asyncio.run(main())