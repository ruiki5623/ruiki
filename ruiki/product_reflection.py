"""Owner-supervised reflection; reuse existing skill registry and trial validation.

In-memory only. One successful run yields an experimental template, not a
verified ability. No promotion or optimization of dynamic file observations.
"""
from dataclasses import asdict
from .evolution_r27 import EvolutionBook, JUDGMENTS, CODES
from .skills_r27 import derive
from .personal import key_name
from .workflow import PlanRun


def reflection_report(run):
    if not isinstance(run,PlanRun):
        raise ValueError('PLAN_REQUIRED')
    run.check_history()
    advice=run.recovery_advice()
    attempts=[{'step':i+1,'kind':kind,'ok':ok,
               'failure':None if ok else code if code in CODES else 'UNCLASSIFIED',
               'seconds':round(elapsed,6)}
              for i,kind,ok,code,elapsed in run.attempt_log]
    return {**run.progress(),'run_id':run.run_id,'attempt_log':attempts,
            'elapsed_seconds':round(run.elapsed_seconds,6),
            'recovery_advice':asdict(advice) if advice else None,
            'semantic_success_verified':False,
            'optimization':'NOT_ASSESSED','promotion':'NOT_AUTHORIZED'}


class ProductReflection:
    def __init__(self):
        self._registry=None
        self.clear_review()

    def clear_review(self):
        self._review=None

    def close(self):
        self.clear_review()
        if self._registry is not None:
            self._registry.book.close()
            self._registry=None

    def registry(self):
        if self._registry is None:
            self._registry=EvolutionBook(None)
        return self._registry

    def _binding(self,run):
        run.check_history()
        return (run.run_id,run.text,run.steps,run.state,run.cursor,
                tuple(run.attempt_log),tuple(run.outcomes),tuple(sorted(run.recovered)),
                run.elapsed_seconds,run.pins,run.variant,run._trial_binding)

    def reviewed(self,run):
        return self._review is not None and self._review[0][0]==run.run_id

    def review(self,run,judgment):
        if judgment not in JUDGMENTS:
            raise ValueError('REVIEW_JUDGMENT')
        binding=self._binding(run)
        if judgment=='PASS' and run.state!='DONE':
            raise ValueError('INCOMPLETE_CANNOT_PASS')
        if self._review is not None and self._review[0][0]==run.run_id:
            raise ValueError('TRIAL_ALREADY_REVIEWED')
        if run.pins:
            self.registry().record(run,judgment)
        self._review=(binding,judgment)
        return {'judgment':judgment,'source':'OWNER_REPORTED',
                'run_id':run.run_id,'verified':False,'promotion':'NOT_AUTHORIZED'}

    def save(self,run,name,sample=''):
        if self._review!=(self._binding(run),'PASS'):
            raise ValueError('OWNER_PASS_REQUIRED')
        if any(s.kind!='files' for s in run.steps):
            raise ValueError('PRODUCT_PLAN_FILE_LOOKUP_ONLY')
        digest=self.registry().book.save(key_name(name),run,sample=sample,observed=True)
        return {'name':name,'digest':digest,'status':'EXPERIMENTAL_TEMPLATE',
                'verified':False,'promotion':'NOT_AUTHORIZED'}

    def preview(self,run,name,sample=''):
        template,kinds=derive(run.text,sample)
        return {'name':key_name(name),'template':template,'kinds':kinds,
                'status':'EXPERIMENTAL_TEMPLATE','scope_saved':False,
                'goal_binding_saved':False,'execution_authorized':False}
