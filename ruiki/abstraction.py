"""R14: lossless typed knowledge factoring, not proof of semantic equivalence."""
import json
import math
import re

SIG = {'mul': (('mm', 'ratio'), 'mm'), 'div': (('mm', 'mm'), 'ratio'),
       'add': (('mm', 'mm'), 'mm')}
KINDS = {'mm', 'ratio'}


def encode(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def validate(record):
    if type(record) is not dict or set(record) != {'id', 'domain', 'expr', 'guards', 'sources'}:
        raise ValueError('RECORD')
    for key in ('id', 'domain'):
        if type(record[key]) is not str or not 1 <= len(record[key]) <= 128: raise ValueError('METADATA')
    for key in ('guards', 'sources'):
        v = record[key]
        if type(v) is not list or not 1 <= len(v) <= 16 or any(type(s) is not str or not 1 <= len(s) <= 256 for s in v): raise ValueError('METADATA')
    count = 0
    def visit(t, depth=0):
        nonlocal count
        count += 1
        if count > 64 or depth > 16: raise ValueError('BUDGET')
        if type(t) is not list or len(t) < 3 or type(t[0]) is not str or type(t[1]) is not str or t[1] not in KINDS: raise ValueError('TREE')
        op, kind = t[:2]
        if op == 'ref':
            if len(t)!=3 or type(t[2]) is not str or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',t[2]): raise ValueError('REF')
        elif op == 'lit':
            if len(t)!=3 or type(t[2]) not in (int,float) or abs(t[2])>1e12 or not math.isfinite(t[2]): raise ValueError('LITERAL')
        else:
            if op not in SIG: raise ValueError('OP')
            args,out=SIG[op]
            if len(t)!=len(args)+2 or kind!=out or tuple(visit(a,depth+1) for a in t[2:])!=args: raise ValueError('TYPE')
        return kind
    visit(record['expr'])
    return record


def shape(expr):
    slots={}; bindings=[]
    def walk(t):
        if t[0] in ('ref','lit'):
            key=encode(t)
            if key not in slots:
                slots[key]=len(bindings); bindings.append(t[2])
            return ['slot',t[0],t[1],slots[key]]
        return t[:2]+[walk(a) for a in t[2:]]
    return walk(expr),bindings


def _shape_validated(expr):
    # The caller has validated all leaves. repr preserves int/float and signed zero.
    slots = {}; bindings = []
    def walk(t):
        if t[0] in ('ref', 'lit'):
            value = t[2]
            key = (t[0], t[1], repr(value) if t[0] == 'lit' else value)
            if key not in slots:
                slots[key] = len(bindings); bindings.append(value)
            return ('slot', t[0], t[1], slots[key])
        return (t[0], t[1], *(walk(a) for a in t[2:]))
    return walk(expr), bindings


def _lists(t):
    return [(_lists(v) if type(v) is tuple else v) for v in t]


def pack(records):
    if type(records) is not list or not 1<=len(records)<=1000: raise ValueError('CORPUS')
    ids=set(); groups={}
    for i,r in enumerate(records):
        validate(r)
        if r['id'] in ids: raise ValueError('DUPLICATE')
        ids.add(r['id']); pattern,bindings=_shape_validated(r['expr'])
        groups.setdefault(pattern,[]).append((i,bindings))
    result={'templates':[], 'records':list(records)}
    for pattern,group in groups.items():
        if len(group)<2: continue
        index=len(result['templates']); pattern=_lists(pattern)
        replacements=[]
        for i,bindings in group:
            r={k:v for k,v in records[i].items() if k!='expr'}
            r.update(template=index,bindings=bindings); replacements.append((i,r))
        # Include template, reference, binding, and comma overhead; preserve order.
        # Only the expr field changes into bindings and template fields.
        # Other metadata bytes cancel exactly (16 bytes of extra keys/separator).
        cost=len(encode(pattern))+int(index>0)+sum(16+len(encode(r['bindings']))+len(str(index))-len(encode(records[i]['expr'])) for i,r in replacements)
        if cost<0:
            result['templates'].append(pattern)
            for i,r in replacements: result['records'][i]=r
    return result


def unpack(bundle):
    if type(bundle) is not dict or set(bundle)!={'templates','records'}: raise ValueError('BUNDLE')
    templates,records=bundle['templates'],bundle['records']
    if type(templates) is not list or len(templates)>1000 or type(records) is not list or not 1<=len(records)<=1000: raise ValueError('BUNDLE')
    result=[]; ids=set()
    for row in records:
        if type(row) is not dict: raise ValueError('RECORD')
        if 'expr' in row: r=row
        else:
            if set(row)!={'id','domain','guards','sources','template','bindings'}: raise ValueError('RECORD')
            i,b=row['template'],row['bindings']
            if type(i) is not int or not 0<=i<len(templates) or type(b) is not list or len(b)>64: raise ValueError('BINDINGS')
            seen=set(); count=0
            def expand(t,depth=0):
                nonlocal count
                count+=1
                if count>64 or depth>16 or type(t) is not list or len(t)<3: raise ValueError('PATTERN')
                if t[0]=='slot':
                    if len(t)!=4 or t[1] not in ('ref','lit') or type(t[3]) is not int or not 0<=t[3]<len(b): raise ValueError('SLOT')
                    seen.add(t[3]); return [t[1],t[2],b[t[3]]]
                return t[:2]+[expand(a,depth+1) for a in t[2:]]
            expr=expand(templates[i])
            if seen!=set(range(len(b))): raise ValueError('BINDINGS')
            r={k:v for k,v in row.items() if k not in ('template','bindings')}; r['expr']=expr
        validate(r)
        if r['id'] in ids: raise ValueError('DUPLICATE')
        ids.add(r['id']); result.append(r)
    return result
