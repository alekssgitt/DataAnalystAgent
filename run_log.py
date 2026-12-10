import json
from pathlib import Path

log_dir = Path(__file__).with_name("logs")


class RunLog:
    def __init__(self, question: str):
        log_dir.mkdir(exist_ok=True)
        numbers = [int(path.stem) for path in log_dir.glob("*.jsonl") if path.stem.isdigit()]
        self.path = log_dir / f"{max(numbers, default=0) + 1}.jsonl"
        self.event("start", question=question)

    def event(self, kind: str, **fields) -> None:
        entry = {"event": kind, **fields}
        with self.path.open("a") as log:
            log.write(json.dumps(entry, default=str) + "\n")
