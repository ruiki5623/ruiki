"""R15 pilot: explicit domain mapping, evidence pin and pure typed compilation."""
from dataclasses import dataclass
from hashlib import sha256
from .abstraction import validate, encode
from .kernel import Value, validate_value, run, valid_id

OPS = {'mul': 'scale', 'div': 'ratio', 'add': 'add_length'}

@dataclass(frozen=True)
class Ticket:
    claim: str
    fingerprint: str
    record_hash: str
    adapter_hash: str


def fingerprint(x):
    return sha256(encode(x)).hexdigest()


def compile_record(record, adapter, values):
    validate(record)
    if type(adapter) is not dict or set(adapter) != {'domain','mapping','guards'} or adapter['domain'] != record['domain']:
        raise ValueError('DOMAIN')
    mapping, required = adapter['mapping'], adapter['guards']
    if type(mapping) is not dict or type(required) is not list or not 1 <= len(required) <= 16 or any(type(g) is not str or not g for g in required):
        raise ValueError('ADAPTER')
    if type(values) is not dict or set(values) != set(mapping.values()) or any(not valid_id(v) for v in mapping.values()) or len(set(mapping.values())) != len(mapping):
        raise ValueError('MAPPING')
    nodes=[]; inputs={}; refs=set(); cache={}
    def visit(t):
        key=encode(t)
        if key in cache: return cache[key]
        op,kind=t[:2]
        if op=='ref':
            ref=t[2]; refs.add(ref)
            if ref not in mapping: raise ValueError('MAPPING')
            v=values[mapping[ref]]
            if type(v) is not Value or v.kind!=kind: raise ValueError('TYPE')
            name='input'+str(len(inputs)); inputs[name]=validate_value(v)
        elif op=='lit':
            name='input'+str(len(inputs)); inputs[name]=validate_value(Value(kind,t[2]))
        else:
            args=[visit(a) for a in t[2:]]
            name='node'+str(len(nodes)); nodes.append(dict(id=name,op=OPS[op],args=args))
        cache[key]=name
        return name
    output=visit(record['expr'])
    if refs!=set(mapping): raise ValueError('MAPPING')
    return nodes,inputs,output


def evidence(runtime, record):
    state,fp=runtime._claim(record['id'])
    ids={r[0] for r in runtime.db.execute('''SELECT DISTINCT e.id FROM evidence e
        JOIN source_head h ON h.id=e.id AND h.rev=e.rev
        JOIN source_rev r ON r.id=e.id AND r.rev=e.rev
        WHERE e.claim=? AND e.stance='support' AND r.active=1''',(record['id'],))}
    if state!='supported' or set(record['sources'])!=ids: raise ValueError('EVIDENCE')
    return fp


def authorize(runtime,record,adapter,approved):
    if approved is not True: raise ValueError('APPROVAL')
    validate(record)
    if type(adapter) is not dict or adapter.get('domain')!=record['domain']: raise ValueError('DOMAIN')
    with runtime.tx():
        return Ticket(record['id'],evidence(runtime,record),fingerprint(record),fingerprint(adapter))


def invoke(runtime,ticket,record,adapter,values,guards):
    if type(ticket) is not Ticket or ticket.claim!=record['id'] or ticket.record_hash!=fingerprint(record) or ticket.adapter_hash!=fingerprint(adapter):
        raise ValueError('STALE_TICKET')
    nodes,inputs,output=compile_record(record,adapter,values)
    if type(guards) is not dict or any(guards.get(g) is not True for g in record['guards']+adapter['guards']): raise ValueError('DOMAIN_GUARD')
    with runtime.tx():
        if evidence(runtime,record)!=ticket.fingerprint: raise ValueError('STALE_EVIDENCE')
        return run(nodes,inputs,guards)[output] if nodes else inputs[output]
