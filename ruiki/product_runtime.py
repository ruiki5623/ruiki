"""One product session, using the existing reviewed shell and kernel.

No persistent user state. No model output can submit input or confirm actions.
A UI adapter may supply a typed input boundary; it does not parse model output
to determine approval state.
"""
from .chat import Router, Session, shell
from .product_plan import ProductPlan


class ProductRuntime:
    def __init__(self, port=8080, model='local', deadline=60, emotion='semi'):
        self.router=Router(port,model,deadline,adaptive=True,conversation_preview=True)
        self.session=Session(emotion,structured=True,adaptive_context=True)
        self.plan=ProductPlan(self.session.knowledge,self.router)
        self._used=False

    def run(self, stdin=None, stdout=None, *, on_input=None, on_complete=None):
        if self._used:
            raise ValueError('PRODUCT_SESSION_ALREADY_USED')
        self._used=True
        try:
            result=shell(self.router,stdin,stdout,session=self.session,
                         grounded_calculations=True,on_input=on_input,product_plan=self.plan)
            if on_complete is not None:
                on_complete(self.session.knowledge)
            return result
        finally:
            self.plan.clear()
            self.session.reset()
