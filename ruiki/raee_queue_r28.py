"""Bounded queue for the built-in synthetic R27 experiments."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

from .raee_r28 import MAX_REPORT_BYTES, review, run_worker, stop_reason, write_latest

SCHEMA = "ruiki.raee.queue.1"


@dataclass(frozen=True)
class Task:
    name: str
    dependencies: tuple[str, ...] = ()
    priority: int = 0


TASKS = (Task("batch", priority=10), Task("profile", ("batch",)))
FINAL = {"SUCCEEDED", "FAILED", "INTERRUPTED"}


def validate_registry(tasks):
    graph = {task.name: set(task.dependencies) for task in tasks}
    if len(graph) != len(tasks) or any(deps - graph.keys() for deps in graph.values()):
        raise ValueError("INVALID_TASK_REGISTRY")
    remaining = set(graph)
    while remaining:
        ready = {name for name in remaining if not (graph[name] & remaining)}
        if not ready:
            raise ValueError("TASK_DEPENDENCY_CYCLE")
        remaining -= ready


def next_task(tasks, attempts, maximum):
    counts = Counter(attempt["task"] for attempt in attempts)
    done = {attempt["task"] for attempt in attempts if attempt["status"] == "SUCCEEDED"}
    ready = [task for task in tasks if task.name not in done and counts[task.name] < maximum
             and done.issuperset(task.dependencies)]
    return min(ready, key=lambda task: (-task.priority, task.name), default=None)


def source_digest():
    root = Path(__file__).resolve().parent
    digest = sha256()
    for path in sorted(root.rglob("*.py")):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def load_checkpoint(path, identity, maximum):
    if path.is_symlink():
        raise ValueError("INVALID_QUEUE_CHECKPOINT_PATH")
    if not path.exists():
        return {**identity, "attempts": []}
    if path.stat().st_size > MAX_REPORT_BYTES:
        raise ValueError("QUEUE_CHECKPOINT_LIMIT")
    checkpoint = json.loads(path.read_bytes())
    if any(checkpoint.get(key) != value for key, value in identity.items()):
        raise ValueError("QUEUE_CHECKPOINT_IDENTITY")
    attempts = checkpoint["attempts"]
    if type(attempts) is not list or len(attempts) > len(TASKS) * maximum:
        raise ValueError("QUEUE_CHECKPOINT_ATTEMPTS")
    for i, attempt in enumerate(attempts):
        expected = next_task(TASKS, attempts[:i], maximum)
        if (expected is None or attempt.get("task") != expected.name
                or attempt.get("status") not in FINAL | {"RUNNING"}
                or (attempt["status"] == "RUNNING" and i != len(attempts) - 1)):
            raise ValueError("QUEUE_CHECKPOINT_HISTORY")
        if attempt["status"] == "SUCCEEDED" and attempt.get("result", {}).get(
                "evidence", {}).get(expected.name, {}).get("status") != "PASS":
            raise ValueError("QUEUE_CHECKPOINT_EVIDENCE")
    return checkpoint


def run_queue(monitor, args, end, diagnostics):
    validate_registry(TASKS)
    maximum = args.retry_budget + 1
    path = args.output_dir / "raee-queue.json"
    identity = {"schema": SCHEMA, "source_sha256": source_digest(),
                "max_attempts_per_task": maximum}
    checkpoint = load_checkpoint(path, identity, maximum)
    attempts = checkpoint["attempts"]

    def save():
        write_latest(path, checkpoint, schema=SCHEMA)

    def summary(status):
        return {"status": status, "queue_attempts": len(attempts),
                "checkpoint_saved": bool(attempts),
                "resumable": bool(attempts) and next_task(TASKS, attempts, maximum) is not None}

    if attempts and attempts[-1]["status"] == "RUNNING":
        attempts[-1].update(status="INTERRUPTED", result={"status": "PREVIOUS_RUN_INTERRUPTED"})
        save()
    while task := next_task(TASKS, attempts, maximum):
        if reason := stop_reason(args, end):
            return summary(reason)
        attempt = {"task": task.name, "status": "RUNNING"}
        attempts.append(attempt)
        save()
        try:
            result = run_worker(monitor, args, end, task.name, diagnostics)
        except KeyboardInterrupt:
            result = {"status": "STOPPED_BY_OWNER"}
        worker_status = result["status"]
        if worker_status.startswith(("CANCELED_", "STOPPED_")):
            attempt.update(status="INTERRUPTED", result=result)
            save()
            return summary(worker_status)
        passed = (worker_status == "REVIEW_REQUIRED"
                  and result["evidence"][task.name]["status"] == "PASS")
        attempt.update(status="SUCCEEDED" if passed else "FAILED", result=result)
        save()
    evidence = {attempt["task"]: attempt["result"]["evidence"][attempt["task"]]
                for attempt in attempts if attempt["status"] == "SUCCEEDED"}
    if evidence.keys() != {task.name for task in TASKS}:
        return summary("QUEUE_INCOMPLETE")
    return {**summary("REVIEW_REQUIRED"),
            "proposal": review(evidence["batch"], evidence["profile"])}
