"""Single-process sequential pilot budget: only zero-cost local teachers."""
from .base import BudgetExceeded, PolicyError

class Budget:
    def __init__(self, max_usd=0, max_calls=1):
        if max_usd != 0 or type(max_calls) is not int or not 1 <= max_calls <= 100:
            raise PolicyError("pilot requires zero usd and a bounded call count")
        self.max_calls = max_calls
        self.calls = 0

    def guarded(self, teacher, req):
        if not teacher.is_local or teacher.max_cost(req) != 0:
            raise PolicyError("cloud/paid teacher disabled")
        if self.calls >= self.max_calls:
            raise BudgetExceeded("call limit reached")
        self.calls += 1
        response = teacher.generate(req)
        if response.cost_usd != 0:
            raise PolicyError("nonzero cost reported")
        return response
