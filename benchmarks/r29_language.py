"""Run the frozen Vietnamese language trial on an explicitly approved local model.

One fresh session per dialogue. Optional paired comparison: an owner-selected
clean baseline checkout with the original R29 benchmark module. No auto-score.
"""
from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import random
import re
import subprocess
import sys

from benchmarks.r29_communication import run_arm
from ruiki.companion_r28 import Endpoint
from ruiki.mind_r29 import CommunicationProfile

ROOT = Path(__file__).resolve().parents[1]
CASES = Path(__file__).with_name("r29_language_cases.json")
BASELINE = "a84c9051d3e8efd965c236cbb48c2147d8c06027"
WORKER = """
import json, sys
from benchmarks.r29_communication import run_arm
from ruiki.companion_r28 import Endpoint
from ruiki.mind_r29 import CommunicationProfile
d = json.load(sys.stdin)
a, b = run_arm(Endpoint(**d['endpoint']), d['case'], 'R29',
               d['deadline'], CommunicationProfile(**d['profile']))
print(json.dumps([a, b], ensure_ascii=True))
"""


def revision(path):
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=path,
                                   text=True, timeout=10).strip()


def compare(endpoint, cases, *, deadline=30, seed=2910, baseline=None, profile=None):
    profile = profile or CommunicationProfile()
    rng = random.Random(seed)
    blind, key = [], []
    for case in cases:
        arms = ["candidate"] if baseline is None else ["baseline", "candidate"]
        rng.shuffle(arms)
        answers, mapping, telemetry = {}, {}, {}
        for label, arm in zip(("A", "B"), arms):
            if arm == "candidate":
                answer, stats = run_arm(endpoint, case, "R29", deadline, profile)
            else:
                request = {"endpoint": asdict(endpoint), "case": case, "deadline": deadline,
                           "profile": profile.document()}
                # Separate process + checkout: the baseline imports its own source.
                # Disallow inherited PYTHONPATH from redirecting those imports.
                import os
                env = dict(os.environ)
                env.pop("PYTHONPATH", None)
                result = subprocess.run(
                    [sys.executable, "-B", "-c", WORKER], cwd=baseline, env=env,
                    input=json.dumps(request, ensure_ascii=True), text=True,
                    encoding="utf-8", capture_output=True, check=True,
                    timeout=len(case["turns"])*(deadline+10)+15)
                answer, stats = json.loads(result.stdout)
            answers[label], mapping[label], telemetry[label] = answer, arm, stats
        blind.append({"id":case["id"], "category":case["category"], "review":case["review"], "answers":answers})
        key.append({"id":case["id"], "mapping":mapping, "telemetry":telemetry})
    return blind, key


def main(argv=None):
    p = ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--model", default="local")
    p.add_argument("--deadline", type=float, default=30)
    p.add_argument("--seed", type=int, default=2910)
    p.add_argument("--reported-model-sha256", required=True)
    p.add_argument("--baseline-dir", type=Path)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--approve-local-context", action="store_true")
    args = p.parse_args(argv)
    if not args.approve_local_context:
        p.error("Verify endpoint identity and explicitly approve synthetic context")
    if not re.fullmatch(r"[a-fA-F0-9]{64}", args.reported_model_sha256):
        p.error("Supply owner-verified GGUF SHA256")
    if not .1 <= args.deadline <= 120:
        p.error("Invalid deadline")
    baseline = args.baseline_dir.resolve() if args.baseline_dir is not None else None
    if baseline is not None:
        if baseline == ROOT or revision(baseline) != BASELINE:
            p.error("Baseline must be a separate checkout at " + BASELINE)
        if subprocess.check_output(["git","status","--porcelain"],cwd=baseline,text=True,timeout=10).strip():
            p.error("Baseline checkout must be clean")
    endpoint = Endpoint(args.port, args.model)
    raw = CASES.read_bytes()
    cases = json.loads(raw)
    args.output_dir.mkdir(exist_ok=False)
    profile = CommunicationProfile()
    blind, key = compare(endpoint, cases, deadline=args.deadline, seed=args.seed, baseline=baseline, profile=profile)
    for name, data in (
        ("blind-review.json", {"rubric":"Rate naturalness 1-5, register, context, language/format, correctness and unsupported claims; A/B/tie if paired.", "cases":blind}),
        ("owner-key.json", {"candidate_commit":revision(ROOT), "baseline_commit":BASELINE if baseline else None,
                            "profile":profile.document(), "model":asdict(endpoint), "owner_reported_model_sha256":args.reported_model_sha256.lower(),
                            "dataset_sha256":hashlib.sha256(raw).hexdigest(), "seed":args.seed, "deadline":args.deadline,
                            "note":"Model-reported usage and client latency; no independent model identity or quality score.", "cases":key}),
    ):
        with (args.output_dir/name).open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
    print(f"Recorded {len(cases)} synthetic dialogues; manual review required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
