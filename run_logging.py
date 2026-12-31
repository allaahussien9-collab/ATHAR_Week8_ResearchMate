import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

from agents.tracing import TracingProcessor


class LocalTraceLogger(TracingProcessor):
    def __init__(self):
        self.log_dir = Path(__file__).parent / "logs"
        self.log_dir.mkdir(exist_ok=True)
        self.lock = threading.Lock()

    def clean(self, value):
        if hasattr(value, "model_dump"):
            value = value.model_dump(mode="json")

        if isinstance(value, dict):
            return {
                key: (
                    "[REDACTED]"
                    if any(
                        word in str(key).lower()
                        for word in ("api_key", "authorization", "secret")
                    )
                    else self.clean(item)
                )
                for key, item in value.items()
            }

        if isinstance(value, (list, tuple)):
            return [self.clean(item) for item in value]

        if isinstance(value, str):
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                value = value.replace(api_key, "[REDACTED]")

        return value

    def record(self, trace_id, event, data):
        try:
            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "run_id": trace_id,
                "event": event,
                "data": self.clean(data),
            }

            path = self.log_dir / f"{trace_id}.jsonl"

            with self.lock:
                with path.open("a", encoding="utf-8") as file:
                    file.write(
                        json.dumps(
                            entry,
                            ensure_ascii=False,
                            default=str,
                        )
                        + "\n"
                    )

        except Exception as error:
            print(
                "Local logging failed: "
                f"{type(error).__name__}"
            )

    def on_trace_start(self, trace):
        self.record(
            trace.trace_id,
            "run_started",
            trace.export(),
        )

    def on_trace_end(self, trace):
        self.record(
            trace.trace_id,
            "run_ended",
            trace.export(),
        )

    def on_span_start(self, span):
        self.record(
            span.trace_id,
            "operation_started",
            span.export(),
        )

    def on_span_end(self, span):
        data = {
            "span": span.export(),
            "status": "failure" if span.error else "success",
        }

        if span.started_at and span.ended_at:
            start = datetime.fromisoformat(
                span.started_at.replace("Z", "+00:00")
            )
            end = datetime.fromisoformat(
                span.ended_at.replace("Z", "+00:00")
            )
            data["duration_seconds"] = (
                end - start
            ).total_seconds()

        response = getattr(span.span_data, "response", None)

        if response is not None:
            data["model_response"] = response.model_dump(
                mode="json"
            )

        self.record(
            span.trace_id,
            "operation_ended",
            data,
        )

    def shutdown(self):
        pass

    def force_flush(self):
        pass