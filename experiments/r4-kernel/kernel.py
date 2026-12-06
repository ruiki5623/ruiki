"""Bounded pure typed DAG runtime; no IO or arbitrary code evaluation."""
from dataclasses import dataclass
import math
import re

@dataclass(frozen=True)
class Value:
    kind: str
    number: float

SIGNATURES = {
    'ratio': (('mm', 'mm'), 'ratio', 'calibrated'),
    'scale': (('mm', 'ratio'), 'mm', 'uniform'),
    'rpm': (('hz', 'ppr'), 'rpm', 'tachometer'),
    'add_length': (('mm', 'mm'), 'mm', None),
}
KINDS = {'mm', 'ratio', 'hz', 'ppr', 'rpm'}

def valid_id(x):
    return type(x) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', x) is not None

def validate_value(v):
    if type(v) is not Value or v.kind not in KINDS or type(v.number) not in (int, float) or abs(v.number) > 1e12 or not math.isfinite(v.number):
        raise ValueError('VALUE')
    if v.number < 0 or (v.kind == 'ppr' and (v.number < 1 or v.number % 1)):
        raise ValueError('RANGE')
    return v

def evaluate(op, args):
    a,b = (v.number for v in args)
    if op == 'ratio':
        if a <= 0 or b <= 0: raise ValueError('RANGE')
        out = a/b
    elif op == 'scale':
        if a <= 0 or b <= 0: raise ValueError('RANGE')
        out = a*b
    elif op == 'rpm': out = a*60/b
    elif op == 'add_length': out = a+b
    else: raise ValueError('OP')
    return validate_value(Value(SIGNATURES[op][1],out))

def run(plan, inputs, guards, budget=64):
    if type(budget) is not int or not 1 <= budget <= 64: raise ValueError('BUDGET')
    if type(plan) is not list or not 1 <= len(plan) <= 64 or len(plan)>budget: raise ValueError('BUDGET')
    if type(inputs) is not dict or len(inputs)>64 or type(guards) is not dict: raise ValueError('INPUT')
    values={}; types={}; nodes={}
    for k,v in inputs.items():
        if not valid_id(k): raise ValueError('ID')
        values[k]=validate_value(v); types[k]=v.kind
    for n in plan:
        if type(n) is not dict or set(n)!={'id','op','args'}: raise ValueError('SCHEMA')
        k,op,args=n['id'],n['op'],n['args']
        if not valid_id(k) or k in types: raise ValueError('ID')
        if type(op) is not str or op not in SIGNATURES: raise ValueError('OP')
        signature,out,guard=SIGNATURES[op]
        if type(args) is not list or len(args)!=len(signature) or not all(valid_id(a) for a in args): raise ValueError('ARITY')
        if guard and guards.get(guard) is not True: raise ValueError('GUARD')
        types[k]=out; nodes[k]=(op,args)
    for op,args in nodes.values():
        for a,t in zip(args,SIGNATURES[op][0]):
            if a not in types: raise ValueError('MISSING')
            if types[a]!=t: raise ValueError('TYPE')
    order=[]; visiting=set(); done=set(values)
    def visit(k):
        if k in done: return
        if k in visiting: raise ValueError('CYCLE')
        visiting.add(k)
        for a in nodes[k][1]: visit(a)
        visiting.remove(k); done.add(k); order.append(k)
    for k in nodes: visit(k)
    for k in order:
        op,args=nodes[k]; values[k]=evaluate(op,[values[a] for a in args])
    return {k:values[k] for k in order}
