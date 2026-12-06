"""Disposable synthetic demo. No existing user database is opened or modified."""
import argparse
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from dataclasses import asdict
from time import perf_counter
from verified import VerifiedRuntime
from pipeline import LocalModel, run_request


class DemoSelector:
    def select(self, task, descriptions):
        return 0 if len(descriptions)==1 else None


def demo(port=None, model='local'):
    with TemporaryDirectory() as directory:
        r = VerifiedRuntime(Path(directory)/'demo.db')
        try:
            for name in ('fixture_a','fixture_b'):
                r.publish(name,name,1,'synthetic support')
                r.link('scale_contract',name,1,'support','synthetic support')
            r.stage_plan('scale',1,'scale_contract',[dict(id='out',op='scale',args=['length','factor'])])
            r.catalog_skill('scale',1,'cad','tỉ lệ kích thước')
            r.promote('scale',1,0,True)
            request = dict(task='Scale 12 mm by a factor of 2',query='ti le',domain='cad',
                           inputs={'length':{'kind':'mm','number':12},'factor':{'kind':'ratio','number':2}})
            selector = DemoSelector() if port is None else LocalModel(port,model=model)
            start = perf_counter()
            result = run_request(r,selector,json.dumps(request).encode(),{'uniform':True})
            return dict(mode='deterministic_mock' if port is None else 'loopback_endpoint',
                        model_label=None if port is None else model,
                        elapsed_ms=round((perf_counter()-start)*1000,3),
                        result=None if result is None else {k:asdict(v) for k,v in result.items()},
                        correct=result is not None and result['out'].number==24,
                        token_usage=None, model_identity_verified=False)
        finally: r.db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-port',type=int,default=None)
    parser.add_argument('--model',default='local')
    args=parser.parse_args()
    result=demo(args.model_port,args.model)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result['correct'] else 1)
