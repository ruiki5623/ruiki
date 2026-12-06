"""Interactive synthetic sandbox: explicit commands or optional local LLM proposals."""
import http.client
import json
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .adapter import LocalModel, strict_json, MAX_REQUEST, MAX_RESPONSE
from .core import Core, FIELDS, GUARD
from .kernel import Value, validate_value

MAX_TASK = 2048
GUARD_TEXT = {'scale': 'uniform scaling applies', 'rpm': 'frequency is measured tachometer pulses and pulses/revolution is correct'}


def proposal(doc):
    if type(doc) is not dict or set(doc) != {'goal', 'inputs'} or type(doc['inputs']) is not dict:
        raise ValueError('PROPOSAL_SCHEMA')
    goal = doc['goal']
    if goal is None and not doc['inputs']: return doc
    if type(goal) is not str or goal not in FIELDS or set(doc['inputs']) != set(FIELDS[goal]):
        raise ValueError('PROPOSAL_SCHEMA')
    for name, kind in FIELDS[goal].items():
        validate_value(Value(kind, doc['inputs'][name]))
    return doc


def explicit(text):
    parts = text.split()
    if not parts or parts[0] not in FIELDS: return None
    if len(parts) != 3: raise ValueError('COMMAND: scale LENGTH_MM FACTOR or rpm FREQUENCY_HZ PULSES_PER_REV')
    return proposal({'goal': parts[0], 'inputs': dict(zip(FIELDS[parts[0]], map(float, parts[1:])))})


def usage(doc):
    u = doc.get('usage')
    if type(u) is not dict: return None
    result = {k:u[k] for k in ('prompt_tokens','completion_tokens','total_tokens') if type(u.get(k)) is int and 0 <= u[k] <= 10**9}
    return result or None


def adaptive_reply(doc):
    """Model text is not authority; only a typed proposal can reach confirmation."""
    if type(doc) is not dict or type(doc.get('kind')) is not str:
        raise ValueError('ADAPTIVE_SCHEMA')
    kind = doc['kind']
    if kind == 'answer' and set(doc) == {'kind','text'}:
        text = doc['text']
        if type(text) is str and 1 <= len(text) <= 2048 and text.strip() and len(text.encode('utf-8')) <= 8192:
            return doc
    if kind == 'calculation' and set(doc) == {'kind','proposal'}:
        if proposal(doc['proposal'])['goal'] is not None: return doc
    if kind == 'abstain' and set(doc) == {'kind'}: return doc
    raise ValueError('ADAPTIVE_SCHEMA')


def request_route(port, model, task, adaptive=False):
    LocalModel(port, model, timeout=30)
    if type(task) is not str or not 1 <= len(task) <= MAX_TASK: raise ValueError('TASK')
    prompt = ('Extract ONLY explicitly given values for the requested calculation. '
              'Output only JSON {"goal":"scale","inputs":{"length":number,"factor":number}} '
              'or {"goal":"rpm","inputs":{"frequency":number,"pulses":number}}. '
              'Units: length mm, frequency Hz, pulses per revolution, factor dimensionless. '
              'If missing, ambiguous, unsupported, or other units require conversion, return '
              '{"goal":null,"inputs":{}}. Never guess or include guards, approvals or code.')
    if adaptive:
        prompt = ('Respond only with one JSON object. For ordinary conversation or explanation return '
                  '{"kind":"answer","text":"your reply"}. For a requested supported calculation, extract only explicitly given values '
                  'and return {"kind":"calculation","proposal":{"goal":"scale","inputs":{"length":number,"factor":number}}} '
                  'or {"kind":"calculation","proposal":{"goal":"rpm","inputs":{"frequency":number,"pulses":number}}}. '
                  'Units: length mm, frequency Hz, pulses per revolution, factor dimensionless. '
                  'For missing or ambiguous calculation values, other units requiring conversion, unavailable tools or external actions return {"kind":"abstain"}. '
                  'Never guess values or supply guards, approvals or code for execution. Use the user language. '
                  'Do not claim to access files, memory, tools or the internet.')
    payload = {'model':model,'stream':False,'temperature':0,'max_tokens':512 if adaptive else 128,'messages':[{'role':'system','content':prompt},{'role':'user','content':task}]}
    body = json.dumps(payload,ensure_ascii=False).encode('utf-8')
    if len(body)>MAX_REQUEST: raise ValueError('REQUEST_SIZE')
    conn = http.client.HTTPConnection('127.0.0.1',port,timeout=30)
    try:
        conn.request('POST','/v1/chat/completions',body,{'Content-Type':'application/json','Accept-Encoding':'identity'})
        response=conn.getresponse()
        if response.status!=200: raise ValueError('HTTP_STATUS')
        if response.getheader('Content-Encoding','identity').lower()!='identity': raise ValueError('ENCODING')
        raw=response.read(MAX_RESPONSE+1)
        if len(raw)>MAX_RESPONSE: raise ValueError('RESPONSE_SIZE')
    except (OSError,http.client.HTTPException) as exc: raise ValueError('TRANSPORT') from exc
    finally: conn.close()
    doc=strict_json(raw)
    try:
        choices=doc['choices']
        if type(choices) is not list or len(choices)!=1: raise ValueError('RESPONSE_SCHEMA')
        choice=choices[0]; msg=choice['message']; content=msg['content']
        if choice.get('finish_reason')!='stop' or msg.get('tool_calls') or msg.get('function_call') or type(content) is not str or len(content)>(12288 if adaptive else 512):
            raise ValueError('RESPONSE_SCHEMA')
    except (TypeError,AttributeError,KeyError) as exc: raise ValueError('RESPONSE_SCHEMA') from exc
    parsed = strict_json(content)
    return {'reply':adaptive_reply(parsed), 'usage':usage(doc)} if adaptive else {'proposal':proposal(parsed), 'usage':usage(doc)}


class Router:
    def __init__(self,port,model='local',deadline=20,*,adaptive=False):
        LocalModel(port,model)
        if type(deadline) not in (int,float) or not 0.1 <= deadline <= 120: raise ValueError('DEADLINE')
        if type(adaptive) is not bool: raise ValueError('ADAPTIVE_MODE')
        self.port,self.model,self.deadline,self.adaptive=port,model,deadline,adaptive

    def route(self,task):
        if type(task) is not str or not 1<=len(task)<=MAX_TASK: raise ValueError('TASK')
        try:
            p=subprocess.run([sys.executable,'-m','ruiki.chat','--worker'],input=json.dumps(dict(port=self.port,model=self.model,task=task,adaptive=self.adaptive)),text=True,encoding='utf-8',capture_output=True,timeout=self.deadline)
        except subprocess.TimeoutExpired as exc: raise ValueError('MODEL_DEADLINE') from exc
        if p.returncode or len(p.stdout)>(16384 if self.adaptive else 4096): raise ValueError('WORKER')
        doc=strict_json(p.stdout)
        if 'error' in doc: raise ValueError(doc['error'])
        if self.adaptive: return {'reply':adaptive_reply(doc['reply']), 'usage':doc['usage']}
        return {'proposal':proposal(doc['proposal']), 'usage':doc['usage']}


def worker():
    try:
        d=strict_json(sys.stdin.buffer.read(MAX_REQUEST+1))
        result=request_route(d['port'],d['model'],d['task'],d.get('adaptive',False))
    except ValueError as exc: result={'error':str(exc)[:160]}
    sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False).encode('utf-8')+b'\n')


class ExactSelector:
    def select(self,task,descriptions): return 0 if len(descriptions)==1 else None


def seed(runtime):
    # Never install these synthetic sources into a user's persistent knowledge store.
    for sid,inputs,guard,output in [('scale',{'length':['mm',12],'factor':['ratio',2]},'uniform',['mm',24]),('rpm',{'frequency':['hz',10],'pulses':['ppr',2]},'tachometer',['rpm',300])]:
        for suffix in ('a','b'):
            source=sid+suffix
            runtime.publish(source,source,1,'synthetic fixture support')
            runtime.link(sid,source,1,'support','synthetic fixture support')
        for rev in runtime.propose(sid,sid,[(inputs,{guard:True},{'out':output})],'engineering '+sid):
            if runtime.inspect(sid,rev)=='verified':
                runtime.promote(sid,rev,0,True)


def execute_confirmed(runtime,doc,confirmed):
    doc=proposal(doc)
    goal=doc['goal']
    if goal is None or confirmed is not True: return None
    values={k:Value(kind,doc['inputs'][k]) for k,kind in FIELDS[goal].items()}
    return runtime.task(goal,goal,values,{GUARD[goal]:True})


def shell(router=None, stdin=None, stdout=None):
    stdin=sys.stdin if stdin is None else stdin
    stdout=sys.stdout if stdout is None else stdout
    def say(s): print(s,file=stdout,flush=True)
    def read():
        line=stdin.readline(MAX_TASK+2)
        if len(line.rstrip('\r\n'))>MAX_TASK: raise ValueError('LINE_SIZE')
        return line
    with TemporaryDirectory() as d:
        r=Core(Path(d)/'sandbox.db')
        try:
            seed(r)
            say('Ruiki synthetic sandbox. scale LENGTH_MM FACTOR | rpm FREQUENCY_HZ PULSES_PER_REV | quit')
            say('Adaptive local chat and calculation routing enabled.' if getattr(router,'adaptive',False) else 'Local LLM routing enabled.' if router else 'Command mode; no model or network.')
            while True:
                say('ruiki>')
                try: line=read()
                except ValueError: say('LINE_SIZE; session closed'); break
                if not line or line.strip()=='quit': break
                task=line.strip()
                if not task: continue
                try:
                    start=perf_counter(); doc=explicit(task); u=None; mode='command'
                    if doc is None:
                        if router is None: say('Unsupported command'); continue
                        mode='loopback_endpoint'; routed=router.route(task); u=routed['usage']
                        if getattr(router,'adaptive',False):
                            reply=adaptive_reply(routed['reply'])
                            if reply['kind']=='answer':
                                say(json.dumps({'answer':reply['text'],'mode':'local_chat','verified':False,'server_reported_usage':u},ensure_ascii=False)); continue
                            if reply['kind']=='abstain': say('Abstained'); continue
                            doc=reply['proposal']
                        else: doc=proposal(routed['proposal'])
                    elapsed=round((perf_counter()-start)*1000,3)
                    if doc['goal'] is None: say('Abstained'); continue
                    say(json.dumps({'proposal':doc,'mode':mode,'routing_ms':elapsed,'server_reported_usage':u},ensure_ascii=False))
                    say('Type yes to confirm values AND '+GUARD_TEXT[doc['goal']]+':')
                    answer=read()
                    if not answer: break
                    result=execute_confirmed(r,doc,answer.strip()=='yes')
                    say(json.dumps({'result':None if result is None else {k:asdict(v) for k,v in result.items()}}))
                except ValueError as exc:
                    say('Rejected: '+str(exc))
                    if str(exc)=='LINE_SIZE': break
        finally: r.close()


if __name__=='__main__' and sys.argv[1:]==['--worker']: worker()
