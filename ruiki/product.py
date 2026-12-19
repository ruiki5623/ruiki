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
    mode.add_argument('--diagnose',action='store_true',help='read-only runtime prerequisites and language inventory; no model start or inference')
    p.add_argument('--verify-baseline',action='store_true',help='with --diagnose, explicitly validate pinned baseline files')
    mode.add_argument('--start-owned-model',action='store_true',help='explicitly start verified R25 model; stop only this child when Ruiki exits')
    mode.add_argument('--no-model',action='store_true',help='explicit command-only session; no model discovery or requests')
    p.add_argument('--baseline',type=Path,default=BASELINE)
    p.add_argument('--load-checkpoint',type=Path,help='explicit synthetic encrypted slot import (CLI only)')
    p.add_argument('--save-checkpoint',type=Path,help='explicit synthetic encrypted slot export on normal CLI exit')
    a=p.parse_args()
    checkpoint=bool(a.load_checkpoint or a.save_checkpoint)
    if checkpoint and (not a.cli or a.check or a.diagnose):
        p.error('checkpoint options require --cli and a real session')
    if a.verify_baseline and not a.diagnose:
        p.error('--verify-baseline requires --diagnose')
    if a.diagnose:
        from .product_diagnostics_r28 import report
        print(json.dumps(report(a.model_port,a.baseline,verify_baseline=a.verify_baseline),ensure_ascii=True,allow_nan=False))
        return 0  # observation succeeded; not a release or feature PASS
    runtime=ProductRuntime(a.model_port,a.model,a.deadline,a.emotion,no_model=a.no_model)
    if a.start_owned_model and (a.model_port!=8080 or a.model!='local'):
        p.error('owned baseline requires port 8080 and model alias local')
    if a.check:
        report=health_report(a.model_port)
        print(json.dumps(report,ensure_ascii=True))
        return 0 if report['status']=='READY_REPORTED' else 2
    manager=owned_model(a.baseline) if a.start_owned_model else nullcontext()
    with manager:
        if a.no_model:
            print('Ruiki: model disabled. Use local commands; AI features are unavailable.',flush=True)
        else:
            report=health_report(a.model_port)
            if report['status']!='READY_REPORTED':
                print('Ruiki: model endpoint not ready. Use --no-model for local commands or --start-owned-model for the verified baseline.',file=sys.stderr)
                return 2
            print('Local endpoint reported ready; identity and inference not attested.',flush=True)
        if a.cli:
            print('Ruiki product candidate — synthetic data only; no automatic persistence.')
            if checkpoint:
                import getpass
                import warnings
                from .session_checkpoint_r27 import load,save
                from .encrypted_backup import cipher
                if not sys.stdin.isatty():
                    raise ValueError('CHECKPOINT_TTY_REQUIRED')
                # Reject missing crypto before collecting a secret or user data.
                cipher(bytes(32))
                if a.save_checkpoint and (a.save_checkpoint.exists() or a.save_checkpoint.is_symlink()):
                    raise ValueError('CHECKPOINT_EXISTS')
                with warnings.catch_warnings():
                    warnings.simplefilter('error',getpass.GetPassWarning)
                    secret=getpass.getpass('Checkpoint passphrase (16+ UTF-8 bytes): ').encode('utf-8')
                    if not 16<=len(secret)<=1024:
                        raise ValueError('PASSPHRASE_LENGTH')
                    if a.save_checkpoint and getpass.getpass('Confirm passphrase: ').encode('utf-8')!=secret:
                        raise ValueError('PASSPHRASE_MISMATCH')
                if a.load_checkpoint:
                    load(runtime.session.knowledge,a.load_checkpoint,secret)
                def finish(knowledge):
                    if a.save_checkpoint:
                        save(knowledge,a.save_checkpoint,secret)
                        print('Encrypted synthetic slot checkpoint created.')
                runtime.run(on_complete=finish)
            else:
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
