import json
from pathlib import Path


def main():
    project_dir = Path(__file__).parent
    log_dir = project_dir / "logs"

    log_files = sorted(
        log_dir.glob("*.jsonl"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    for log_file in log_files:
        completed = None

        with log_file.open(encoding="utf-8") as file:
            for line in file:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if event.get("event") == "research_completed":
                    completed = event["data"]

        if completed is None:
            continue

        output_dir = project_dir / "data" / "recovered"
        output_dir.mkdir(parents=True, exist_ok=True)

        run_id = completed["run_id"]

        report_path = output_dir / f"{run_id}_report.md"
        email_path = output_dir / f"{run_id}_email.txt"

        report_path.write_text(
            completed["report"],
            encoding="utf-8",
        )

        email_path.write_text(
            completed["email_preview"],
            encoding="utf-8",
        )

        print("Completed research recovered successfully.")
        print(f"\nReport: {report_path}")
        print(f"\nEmail preview: {email_path}")
        print(f"\nSession ID: {completed['session_id']}")
        return

    print("No completed research result found in the logs.")


if __name__ == "__main__":
    main()