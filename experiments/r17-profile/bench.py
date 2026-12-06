"""Run from repository root: python experiments/r17-profile/bench.py."""
import importlib.util
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from ruiki import abstraction as current
from test_abstraction import corpus
import reference


def measure(fn, rounds=7):
    fn()
    samples = []
    for _ in range(rounds):
        start = time.perf_counter_ns(); fn(); samples.append((time.perf_counter_ns()-start)/1e6)
    tracemalloc.start()
    try:
        fn(); peak = tracemalloc.get_traced_memory()[1]
    finally: tracemalloc.stop()
    return {'median_ms': statistics.median(samples), 'samples_ms':samples, 'python_peak_bytes':peak}


def main():
    rows=[]
    for n in (10,100,1000):
        records=corpus(n)
        assert current.encode(reference.pack(records)) == current.encode(current.pack(records))
        a=measure(lambda:reference.pack(records)); b=measure(lambda:current.pack(records))
        rows.append({'records':n,'reference':a,'optimized':b,'speedup':a['median_ms']/b['median_ms']})
    print(json.dumps({'python':sys.version,'platform':platform.platform(),'workload':'repeated synthetic R14 corpus; pack only; input allocated outside measured region','rows':rows},indent=2))

if __name__=='__main__': main()
