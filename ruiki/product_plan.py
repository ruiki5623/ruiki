"""Product plan adapter: reuse PlanRun, checked retrieval and recovery.

Only local file-name lookup; no note DB, contents, network, shell or automatic
execution. One volatile plan per session. Owner approves each step and scope.
"""
from dataclasses import asdict
from pathlib import Path
from .conductor_r27 import route
from .workflow import PlanRun, deterministic_proposal, find_files, _reparse
from .planner_budget import bounded_proposal
from .result_check import check_result
from .session_goals_r27 import assess
from .product_reflection import ProductReflection, reflection_report
import stat
import os
from .memory import encode

MAX_PATH_OUTPUT_BYTES=16384


class ProductPlan:
    def __init__(self, knowledge, router):
        self.knowledge=knowledge
        self.router=router
        self.reflection=ProductReflection()
        self.clear()

    def clear(self):
        self.reflection.clear_review()
        self.run=None
        self.scope=None
        self.scope_identity=None
        self.goal_subject=None
        self.goal_pin=None

    def reset(self):
        self.clear()
        self.reflection.close()

    def status(self):
        if self.run is None:
            return {'state':'NO_PLAN','goal_verified':False}
        p=self.run
        advice=p.recovery_advice()
        return {**p.progress(),'run_id':p.run_id,'steps_detail':[asdict(s) for s in p.steps],
                'scope':str(self.scope) if self.scope is not None else None,
                'goal_subject':self.goal_subject,'goal_verified':False,
                'goal_report':assess(self.knowledge,self.goal_subject) if self.goal_subject is not None else None,
                'recovery_advice':asdict(advice) if advice else None}

    def _criteria(self, subject):
        return tuple((r['key'],r['value'],r['revision'],r['turn'])
                     for r in self.knowledge.facts()
                     if r['key'].startswith(subject+'.goal.'))

    def _gate(self):
        if self.goal_subject is not None:
            if self._criteria(self.goal_subject)!=self.goal_pin:
                raise ValueError('PLAN_GOAL_CHANGED')
            report=assess(self.knowledge,self.goal_subject)
            if len(report['groups'])!=1 or report['groups'][0]['state']!='MET_REPORTED':
                raise ValueError('PLAN_GOAL_NOT_MET')

    def _directory(self, text):
        path=Path(text)
        if not path.is_absolute():
            raise ValueError('PLAN_ABSOLUTE_SCOPE_REQUIRED')
        # Reject UNC/device paths and non-local Windows drive types before scan.
        # This is a conservative drive check, not a filesystem sandbox.
        if os.name=='nt':
            import ctypes
            if len(path.drive)!=2 or path.drive[1]!=':' or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2,3,5,6):
                raise ValueError('PLAN_LOCAL_DRIVE_REQUIRED')
        try:
            info=path.lstat()
            if _reparse(info) or not stat.S_ISDIR(info.st_mode):
                raise ValueError('DIRECTORY_REQUIRED')
            resolved=path.resolve(strict=True)
            # On Windows short-name/case normalization is allowed at initial
            # selection; recheck canonical path and identity at every attempt.
            return resolved
        except (OSError,RuntimeError) as exc:
            raise ValueError('PLAN_SCOPE_UNAVAILABLE') from exc

    def _scope_identity(self,path):
        try:
            info=path.lstat()
            if _reparse(info) or not stat.S_ISDIR(info.st_mode):
                raise ValueError('DIRECTORY_REQUIRED')
            return info.st_dev,info.st_ino
        except OSError as exc:
            raise ValueError('PLAN_SCOPE_UNAVAILABLE') from exc

    def _check_scope(self):
        if self.scope is None:
            raise ValueError('PLAN_SCOPE_REQUIRED')
        scope=self._directory(str(self.scope))
        if scope!=self.scope or self._scope_identity(scope)!=self.scope_identity:
            raise ValueError('PLAN_SCOPE_CHANGED')
        return scope

    def command(self, task, say, read):
        """Return True if handled; EOF at confirmation always declines."""
        verb,_,arg=task.partition(' ')
        if verb not in ('/plan','/plan-ai','/plan-status','/plan-scope','/plan-goal',
                        '/plan-next','/plan-pause','/plan-resume','/plan-stop','/plan-recover',
                        '/plan-reflect','/plan-review','/skill-save','/skills',
                        '/skill-replay','/skill-stats','/skill-revoke'):
            return False
        arg=arg.strip()
        if verb=='/skills' and not arg:
            say({'skills':self.reflection.registry().book.list(),'status':'EXPERIMENTAL_ONLY'})
            return True
        if verb=='/skill-stats' and arg:
            say({'stats':self.reflection.registry().stats(arg),'quality':'OWNER_REPORTED_ONLY',
                 'comparison':'NOT_CONTROLLED','promotion':'NOT_AUTHORIZED'})
            return True
        if verb=='/skill-revoke' and arg:
            row=self.reflection.registry().book.get(arg)
            say({'revoke_preview':{'name':row['name'],'digest':row['digest']}})
            if read('confirm').strip()=='yes':
                self.reflection.registry().book.revoke(arg)
            return True
        if verb=='/skill-replay':
            if self.run is not None and self.run.state not in ('DONE','STOPPED'):
                raise ValueError('PLAN_STOP_FIRST')
            name,_,sample=arg.partition('|')
            p=self.reflection.registry().book.replay(name.strip(),sample.strip())
            if any(s.kind!='files' for s in p.steps):
                raise ValueError('PRODUCT_PLAN_FILE_LOOKUP_ONLY')
            say({'replay_preview':[asdict(s) for s in p.steps],'pins':p.pins,
                 'scope_required':True,'execution_authorized':False})
            if read('confirm').strip()=='yes':
                self.clear()
                self.run=p
                say(self.status())
            return True
        if verb in ('/plan','/plan-ai'):
            if verb=='/plan-ai' and getattr(self.router,'model_disabled',False) is True:
                raise ValueError('MODEL_DISABLED')
            if not arg:
                raise ValueError('PLAN_TASK_REQUIRED')
            if self.run is not None and self.run.state not in ('DONE','STOPPED'):
                raise ValueError('PLAN_STOP_FIRST')
            if verb=='/plan':
                # Explicit canonical steps separated by |. No implicit model.
                p=PlanRun.from_task('\n'.join(x.strip() for x in arg.split('|')))
            else:
                if self.router.port!=8080 or self.router.model!='local':
                    raise ValueError('PLANNER_ENDPOINT_MISMATCH')
                profile,_=route(arg)
                proposal=deterministic_proposal(arg)
                if proposal is None:
                    worker=getattr(self.router,'planner_worker',None)
                    proposal=bounded_proposal(arg,worker=worker) if worker else bounded_proposal(arg)
                p=PlanRun.from_proposal(proposal,profile)
            if any(step.kind!='files' for step in p.steps):
                raise ValueError('PRODUCT_PLAN_FILE_LOOKUP_ONLY')
            say({'plan_preview':[asdict(s) for s in p.steps],
                 'profile':p.profile,'route':p.proposal_route,'execution_authorized':False})
            if read('confirm').strip()=='yes':
                self.clear()
                self.run=p
                say(self.status())
            else:
                say({'status':'PLAN_CANCELLED'})
            return True
        if verb=='/plan-status' and not arg:
            say(self.status())
            return True
        if self.run is None:
            raise ValueError('PLAN_REQUIRED')
        p=self.run
        if verb=='/plan-reflect' and not arg:
            say(reflection_report(p))
            return True
        if verb=='/plan-review':
            if arg not in ('PASS','FAIL','UNKNOWN'):
                raise ValueError('REVIEW_JUDGMENT')
            say({'review_preview':reflection_report(p),'judgment':arg})
            if read('confirm').strip()=='yes':
                say(self.reflection.review(p,arg))
            return True
        if verb=='/skill-save':
            # Existing skill format does not retain goal bindings. Fail closed.
            if self.goal_subject is not None:
                raise ValueError('SKILL_GOAL_BINDING_NOT_PERSISTED')
            name,_,sample=arg.partition('|')
            name,sample=name.strip(),sample.strip()
            say(self.reflection.preview(p,name,sample))
            if read('confirm').strip()=='yes':
                say(self.reflection.save(p,name,sample))
            return True
        if verb=='/plan-scope':
            if p.state not in ('READY','STOPPED','PAUSED'):
                raise ValueError('PLAN_SCOPE_STATE')
            if p.cursor:
                raise ValueError('PLAN_SCOPE_ALREADY_USED')
            directory=self._directory(arg)
            identity=self._scope_identity(directory)
            say({'scope_preview':str(directory),'access':'FILE_NAMES_ONLY'})
            if read('confirm').strip()=='yes':
                if self._directory(str(directory))!=directory or self._scope_identity(directory)!=identity:
                    raise ValueError('PLAN_SCOPE_CHANGED')
                self.scope=directory
                self.scope_identity=identity
        elif verb=='/plan-goal':
            if p.state!='READY' or p.attempt_log:
                raise ValueError('PLAN_GOAL_BINDING_STATE')
            criteria=self._criteria(arg)
            if not criteria:
                raise ValueError('GOAL_UNKNOWN')
            report=assess(self.knowledge,arg)
            say({'goal_binding_preview':report,'gate':'ALL_CRITERIA_MET_REPORTED'})
            if read('confirm').strip()=='yes':
                self.goal_subject=arg
                self.goal_pin=criteria
        elif verb=='/plan-next' and not arg:
            if p.state!='READY':
                raise ValueError('PLAN_NOT_READY')
            p.check_binding()
            self._gate()
            scope=self._check_scope()
            step=p.steps[p.cursor]
            say({'step_preview':asdict(step),'scope':str(scope),'access':'FILE_NAMES_ONLY'})
            if read('confirm').strip()!='yes':
                say({'status':'STEP_CANCELLED'})
                return True
            self._gate()
            p.check_binding()
            if p.pins:
                self.reflection.registry().book.check_pins(p)
            if self._check_scope()!=scope:
                raise ValueError('PLAN_SCOPE_CHANGED')
            if p.begin()!=step:
                raise ValueError('PLAN_CHANGED')
            try:
                result=find_files(scope,step.value)
                check=check_result(step,result,root=scope)
                self._check_scope()
                paths=result['paths'] if check.ok or check.label=='PARTIAL' else []
                if len(encode(paths))>MAX_PATH_OUTPUT_BYTES:
                    p.finish(False,'Output exceeds display budget',failure_code='PARTIAL')
                    say({'status':'PARTIAL','reason':'PATH_OUTPUT_BUDGET','paths':[],
                         'matched_count':len(paths),'content_verified':False})
                else:
                    p.finish(check.ok,check.detail,failure_code=None if check.ok else check.label)
                    say({'check':asdict(check),'paths':paths,'content_verified':False})
            except (OSError,ValueError,RuntimeError):
                if p.state=='RUNNING':
                    p.finish(False,'File lookup failed',failure_code='UNCLASSIFIED')
                say({'status':'FILE_LOOKUP_FAILED'})
        elif verb=='/plan-pause' and not arg:
            p.pause()
        elif verb=='/plan-resume' and not arg:
            self._gate()
            say({'resume_preview':p.progress()})
            if read('confirm').strip()=='yes':
                self._gate()
                if p.pins:
                    self.reflection.registry().book.check_pins(p)
                p.resume(approved=True)
        elif verb=='/plan-stop' and not arg:
            p.stop()
        elif verb=='/plan-recover' and not arg:
            if self.reflection.reviewed(p):
                raise ValueError('REVIEWED_RUN_TERMINAL')
            advice=p.recovery_advice()
            if advice is None:
                raise ValueError('RECOVERY_DENIED')
            self._gate()
            say({'recovery_preview':asdict(advice)})
            if read('confirm').strip()=='yes':
                self._gate()
                if p.pins:
                    self.reflection.registry().book.check_pins(p)
                self.reflection.clear_review()
                p.recover(approved=True)
        else:
            raise ValueError('PLAN_COMMAND')
        say(self.status())
        return True
