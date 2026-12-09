"""Launch the unified RAM-only Ruiki product candidate."""
import argparse
import sys
from .product_runtime import ProductRuntime


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cli',action='store_true')
    p.add_argument('--model-port',type=int,default=8080)
    p.add_argument('--model',default='local')
    p.add_argument('--deadline',type=float,default=60)
    p.add_argument('--emotion',choices=['off','semi','on'],default='semi')
    a=p.parse_args()
    runtime=ProductRuntime(a.model_port,a.model,a.deadline,a.emotion)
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
        print('Ruiki:',type(exc).__name__,file=sys.stderr)
        sys.exit(1)
