"""Compare confirmed exact contract vs historical lexical-selector path."""
import json
import platform
import sqlite3
import statistics
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ruiki import Core, Value
from ruiki.chat import seed, ExactSelector


def main():
    with TemporaryDirectory() as d:
        r=Core(Path(d)/'db')
        try:
            seed(r)
            args=('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3)},{'uniform':True})
            modes={'lexical':lambda:r.task(*args,ExactSelector()),'exact':lambda:r.task(*args)}
            for fn in modes.values():
                for _ in range(20): assert fn()['out']==Value('mm',21)
            samples={k:[] for k in modes}
            for i in range(7):
                for k in (list(modes) if i%2==0 else list(reversed(modes))):
                    start=perf_counter_ns()
                    for _ in range(200): assert modes[k]()['out']==Value('mm',21)
                    samples[k].append((perf_counter_ns()-start)/200/1e6)
            rows={}
            for k,fn in modes.items():
                sql=[];r.db.set_trace_callback(sql.append)
                try: assert fn()['out']==Value('mm',21)
                finally:r.db.set_trace_callback(None)
                rows[k]={'median_ms_per_task':statistics.median(samples[k]),'batch_mean_samples_ms':samples[k],
                         'trace_statements':len(sql),'transactions':sum(s=='BEGIN IMMEDIATE' for s in sql)}
            print(json.dumps({'python':sys.version,'platform':platform.platform(),'sqlite':sqlite3.sqlite_version,
                              'rounds':7,'tasks_per_round':200,'rows':rows},indent=2))
        finally:r.close()

if __name__=='__main__': main()
