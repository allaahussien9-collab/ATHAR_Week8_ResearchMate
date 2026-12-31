import json
from pathlib import Path


def main():
    log_dir = Path(__file__).parent / "logs"
    files = list(log_dir.glob("*.jsonl"))

    if not files:
        print("No log files found.")
        return

    latest_file = max(files, key=lambda file: file.stat().st_mtime)

    with latest_file.open(encoding="utf-8") as file:
        events = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    agent_names = set()
    responses = {}
    failures = []

    for event in events:
        data = event.get("data") or {}

        if event["event"] == "application_error":
            failures.append(data)

        if event["event"] != "operation_ended":
            continue

        span = data.get("span") or {}
        span_data = span.get("span_data") or {}

        if span_data.get("type") == "agent":
            agent_names.add(span_data.get("name", "Unknown"))

        if data.get("status") == "failure":
            failures.append(span.get("error"))

        response = data.get("model_response")

        if response and response.get("id"):
            responses[response["id"]] = response

    input_tokens = 0
    output_tokens = 0
    tool_calls = 0

    for response in responses.values():
        usage = response.get("usage") or {}
        input_tokens += usage.get("input_tokens") or 0
        output_tokens += usage.get("output_tokens") or 0

        for item in response.get("output", []):
            if item.get("type") in (
                "web_search_call",
                "function_call",
            ):
                tool_calls += 1

    print(f"Log file: {latest_file.name}")
    print(f"Recorded events: {len(events)}")

    print("\nRecorded agents:")
    for name in sorted(agent_names):
        print(f"- {name}")

    print(f"\nModel responses captured: {len(responses)}")
    print(f"Tool calls captured: {tool_calls}")
    print(f"Recorded input tokens: {input_tokens}")
    print(f"Recorded output tokens: {output_tokens}")
    print(f"Recorded errors: {len(failures)}")

    if not responses:
        print("\nToken usage unavailable in captured responses.")


if __name__ == "__main__":
    main()