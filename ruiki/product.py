"""Launch the unified RAM-only Ruiki product candidate."""
import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import sys
from .product_runtime import ProductRuntime
from .product_health import health_report
from .desktop import BASELINE, owned_model


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cli',action='store_true')
    p.add_argument('--model-port',type=int,default=8080)
    p.add_argument('--model',default='local')
    p.add_argument('--deadline',type=float,default=60)
    p.add_argument('--emotion',choices=['off','semi','on'],default='semi')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='observe loopback health without starting a model')
    mode.add_argument('--start-owned-model',action='store_true',help='explicitly start verified R25 model; stop only this child when Ruiki exits')
    p.add_argument('--baseline',type=Path,default=BASELINE)
    a=p.parse_args()
    runtime=ProductRuntime(a.model_port,a.model,a.deadline,a.emotion)
    if a.start_owned_model and (a.model_port!=8080 or a.model!='local'):
        p.error('owned baseline requires port 8080 and model alias local')
    if a.check:
        report=health_report(a.model_port)
        print(json.dumps(report,ensure_ascii=True))
        return 0 if report['status']=='READY_REPORTED' else 2
    manager=owned_model(a.baseline) if a.start_owned_model else nullcontext()
    with manager:
        report=health_report(a.model_port)
        if report['status']!='READY_REPORTED':
            print('Ruiki: model endpoint not ready. Start the verified baseline or use --start-owned-model.',file=sys.stderr)
            return 2
        print('Local endpoint reported ready; identity and inference not attested.',flush=True)
        if a.cli:
            print('Ruiki product candidate — RAM-only, synthetic data only.')
            runtime.run()
        else:
            from .product_desktop import run_desktop
            run_desktop(runtime)
    return 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (ValueError,OSError,RuntimeError,ImportError) as exc:
        # Stable validation codes only; no paths or request content.
        code=str(exc)
        print('Ruiki:',code if isinstance(exc,ValueError) and code.isascii() and code.replace('_','').isalnum() and len(code)<=64 else type(exc).__name__,file=sys.stderr)
        sys.exit(1)
