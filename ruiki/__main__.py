"""Run a disposable synthetic demonstration; never touches an existing user database."""
import argparse
from contextlib import closing
import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from . import Core, Value, __version__


class DemoSelector:
    def select(self, task, descriptions): return 0 if len(descriptions)==1 else None


def demo():
    with TemporaryDirectory() as d:
        r=Core(Path(d)/'demo.db')
        try:
            for s in ('fixture_a','fixture_b'):
                r.publish(s,s,1,'synthetic support'); r.link('c',s,1,'support','synthetic support')
            trace=[({'length':['mm',12],'factor':['ratio',2]}, {'uniform':True}, {'out':['mm',24]})]
            revisions=r.propose('scale','c',trace,'engineering scale')
            states=[r.inspect('scale',rev) for rev in revisions]
            r.promote('scale',revisions[states.index('verified')],0,True)
            out=r.task('scale','scale 7 mm by 3',{'length':Value('mm',7),'factor':Value('ratio',3)},{'uniform':True},DemoSelector())
            return {'mode':'synthetic_demo','version':__version__,'states':states,'result':{k:asdict(v) for k,v in out.items()}}
        finally: r.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['demo','shell'])
    p.add_argument('--model-port',type=int)
    p.add_argument('--adaptive',action='store_true',help='enable general local chat and calculation routing')
    p.add_argument('--grounded-calculations',action='store_true',help='experimental narrow current-turn numeric source binding before confirmation')
    p.add_argument('--session',action='store_true',help='enable bounded volatile conversation history')
    p.add_argument('--conversation-preview',action='store_true',help='experimental read-only plain chat with separate explicit calculation routing')
    p.add_argument('--structured-session',action='store_true',help='bounded volatile explicit fact slots and user-turn retrieval')
    p.add_argument('--adaptive-context',action='store_true',help='experimental bounded history and relevant fact selection; /focus PREFIX or off')
    p.add_argument('--emotion',choices=['off','semi','on'],default='off')
    p.add_argument('--memory-workspace',type=Path,help='existing non-sensitive fixture workspace')
    p.add_argument('--allow-note',action='append',default=[],help='exact note key for explicit recall')
    p.add_argument('--model',default='local')
    p.add_argument('--deadline',type=float,default=20)
    args=p.parse_args()
    if args.adaptive and (args.command!='shell' or args.model_port is None): p.error('--adaptive requires shell and --model-port')
    if args.grounded_calculations and (args.command!='shell' or args.model_port is None): p.error('--grounded-calculations requires shell and --model-port')
    if args.conversation_preview and not (args.adaptive and args.grounded_calculations): p.error('--conversation-preview requires --adaptive and --grounded-calculations')
    if args.structured_session and not (args.conversation_preview and args.session): p.error('--structured-session requires --conversation-preview and --session')
    if args.adaptive_context and not args.structured_session: p.error('--adaptive-context requires --structured-session')
    if (args.session or args.emotion!='off') and not args.adaptive: p.error('--session and emotion modes require --adaptive')
    if args.memory_workspace is not None and (not args.adaptive or not args.allow_note): p.error('--memory-workspace requires --adaptive and --allow-note')
    if args.allow_note and args.memory_workspace is None: p.error('--allow-note requires --memory-workspace')
    if args.command=='demo':
        if args.model_port is not None: p.error('--model-port requires shell')
        print(json.dumps(demo(),ensure_ascii=False,indent=2))
    else:
        from .chat import Router, Session, shell
        router=None if args.model_port is None else Router(args.model_port,args.model,args.deadline,adaptive=args.adaptive,conversation_preview=args.conversation_preview)
        session=Session(args.emotion,structured=args.structured_session,adaptive_context=args.adaptive_context) if args.session or args.emotion!='off' else None
        if args.memory_workspace is None: shell(router,session=session,grounded_calculations=args.grounded_calculations)
        else:
            from .workspace import Workspace
            from .memory import MemoryContext
            with closing(Workspace(args.memory_workspace)) as workspace:
                shell(router,session=session,memory_context=MemoryContext(workspace,args.allow_note),grounded_calculations=args.grounded_calculations)
