"""Product-specific router: chat, translation, voice and planner share a gate."""
import subprocess
import sys
from .chat import Router
from .product_tasks_r28 import TaskGate, run_owned_worker


class ProductRouter(Router):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.gate = TaskGate()

    def cancel_session(self):
        self.gate.close()

    def request_scope(self, stop):
        return self.gate.scope(stop)

    def _request(self, request, *, plain_chat, recall):
        with self.gate.slot():
            return super()._request(request, plain_chat=plain_chat, recall=recall)

    def _invoke(self, encoded):
        result = run_owned_worker([sys.executable, '-m', 'ruiki.chat', '--worker'],
                                  encoded.encode('utf-8'), self.deadline,
                                  cancelled=self.gate.cancelled, deadline_code='MODEL_DEADLINE')
        try:
            output = result.stdout.decode('utf-8')
        except UnicodeError as exc:
            raise ValueError('WORKER') from exc
        return subprocess.CompletedProcess(result.args,result.returncode,output,None)

    def planner_worker(self, args, body, timeout, cwd):
        with self.gate.slot():
            return run_owned_worker(args,body,timeout,cwd=cwd,
                                    cancelled=self.gate.cancelled,deadline_code='PLANNER_DEADLINE')
