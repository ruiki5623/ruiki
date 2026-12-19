"""One product session, using the existing reviewed shell and kernel.

No persistent user state. No model output can submit input or confirm actions.
A UI adapter may supply a typed input boundary; it does not parse model output
to determine approval state.
"""
from contextlib import nullcontext
from threading import Lock
from .chat import Session, shell, nonexecution_text
from .voice_conversation_r28 import normalize_transcript
from .product_router_r28 import ProductRouter as Router
from .product_plan import ProductPlan
from .session_goals_r27 import assess
from .session_knowledge_r27 import MAX_FACTS


class _CommandRouter:
    """Keep the same shell contracts, but do not construct a model transport."""
    adaptive = conversation_preview = model_disabled = True
    port = model = None

    def route(self, task, *, session=None, memory=None):
        raise ValueError('MODEL_DISABLED')

    def propose_facts(self, source, keys):
        raise ValueError('MODEL_DISABLED')


class ProductRuntime:
    def __init__(self, port=8080, model='local', deadline=60, emotion='semi', *, no_model=False):
        self.model_disabled = no_model
        self.router = (_CommandRouter() if no_model else
                       Router(port,model,deadline,adaptive=True,conversation_preview=True))
        self.session=Session(emotion,structured=True,adaptive_context=True)
        self.plan=ProductPlan(self.session.knowledge,self.router)
        self._used=False
        self._voice_commit = Lock()

    def voice_reply(self, text):
        '''Called only while desktop input is parked at the command prompt.'''
        task = normalize_transcript(text)
        reply = self.router.route(task, session=self.session)['reply']
        answer = nonexecution_text(reply)
        if not answer or '\0' in answer:
            raise ValueError('VOICE_REPLY')
        # Never hold this lock during inference or playback. Shutdown wins
        # over late responses, even after the model slot has been released.
        with self._voice_commit:
            if self.router.gate.cancelled():
                raise ValueError('MODEL_CANCELED')
            self.session.remember(task, answer)
        return answer

    def cancel(self):
        if not self.model_disabled:
            self.router.cancel_session()

    def request_scope(self, stop):
        return nullcontext() if self.model_disabled else self.router.request_scope(stop)

    def view(self):
        """Detached host snapshot; call only in the session worker at input boundary."""
        session=self.session
        registry=self.plan.reflection._registry
        return {'facts':session.knowledge.facts(),
                'slot_count':len(session.knowledge.checkpoint()['slots']),
                'slot_limit':MAX_FACTS,'goals':assess(session.knowledge),
                'plan':self.plan.status(),
                'skills':registry.book.list() if registry is not None else [],
                'focus':session.focus,'emotion':session.emotion,'mood':session.mood,
                'port':self.router.port,'model_alias':self.router.model,
                'model_disabled':self.model_disabled,
                'trust':'UNVERIFIED_SESSION_DATA','storage':'RAM_ONLY'}

    def run(self, stdin=None, stdout=None, *, on_input=None, on_complete=None, on_approval=None):
        if self._used:
            raise ValueError('PRODUCT_SESSION_ALREADY_USED')
        self._used=True
        try:
            result=shell(self.router,stdin,stdout,session=self.session,
                         grounded_calculations=True,on_input=on_input,product_plan=self.plan,on_approval=on_approval)
            if on_complete is not None:
                on_complete(self.session.knowledge)
            return result
        finally:
            self.cancel()
            self.plan.reset()
            with self._voice_commit:
                self.session.reset()
