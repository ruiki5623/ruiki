"""Bounded volatile user statements and explicit fact slots, not verified truth."""
from dataclasses import dataclass
import re
import unicodedata
from .memory import encode, terms

MAX_EVENTS = 32
EVENT_BYTES = 8192
MAX_FACTS = 8  # Includes tombstones, so revision history cannot grow unbounded.
FACT_BYTES = 1024
CONTEXT_BYTES = 1536
ADAPTIVE_HISTORY_BYTES = 2048
MAX_RETRIEVED = 3
MAX_LEARN_FACTS = 4
MAX_LEARN_BYTES = 1024
MAX_TURN = 2**31-1
KEY = re.compile(r'[a-z][a-z0-9_.-]{0,47}')
STOP = frozenset('toi ban la gi cai nay do hien tai cua cho hay co va the khong mot the nao minh'.split())


def fact_key(key):
    if type(key) is not str or KEY.fullmatch(key) is None:
        raise ValueError('FACT_KEY')
    return key


def fact_value(value):
    if (type(value) is not str or not value or value!=value.strip()
            or len(value.encode('utf-8'))>160
            or any(unicodedata.category(c) in ('Cc','Cf','Zl','Zp') for c in value)):
        raise ValueError('FACT_VALUE')
    return value


def learn_request(source, keys):
    if (type(source) is not str or not source.strip() or source!=source.strip()
            or len(source.encode('utf-8'))>MAX_LEARN_BYTES
            or type(keys) is not list or len(keys)>MAX_FACTS):
        raise ValueError('LEARN_REQUEST')
    for key in keys:
        fact_key(key)
    if len(set(keys))!=len(keys):
        raise ValueError('LEARN_REQUEST')
    return {'source':source,'existing_keys':keys}


def _word_char(char):
    return bool(char) and (char.isalnum() or unicodedata.category(char)[0]=='M' or char=='_')


def _whole_value(source,start,end):
    """Conservative token boundaries; not a semantic entailment check."""
    left=source[start-1] if start else ''
    right=source[end] if end<len(source) else ''
    if _word_char(left) or _word_char(right):
        return False
    # Signs, hyphens and slash can change the value or identifier.
    if left and left in '+-−/.' or right and right in '+-−/':
        return False
    # Reject decimal punctuation inside a larger numeric/identifier token.
    if left==',' and start>=2 and _word_char(source[start-2]):
        return False
    if right in ('.',',') and end+1<len(source) and _word_char(source[end+1]):
        return False
    return True


def fact_candidates(source, doc):
    """Lexical provenance only; the owner must review semantic attribution."""
    learn_request(source,[])
    if (type(doc) is not dict or set(doc)!={'facts'} or type(doc['facts']) is not list
            or len(doc['facts'])>MAX_LEARN_FACTS):
        raise ValueError('LEARN_SCHEMA')
    result=[]
    seen=set()
    for row in doc['facts']:
        if type(row) is not dict or set(row)!={'key','value'}:
            raise ValueError('LEARN_SCHEMA')
        key=fact_key(row['key'])
        value=fact_value(row['value'])
        start=source.find(value)
        if (key in seen or start<0 or source.find(value,start+1)>=0
                or not _whole_value(source,start,start+len(value))):
            raise ValueError('LEARN_UNBOUND')
        seen.add(key)
        result.append({'key':key,'value':value,'span':[start,start+len(value)]})
    return result


def turn_id(n):
    return type(n) is int and 1<=n<=MAX_TURN


def validate_context(data):
    base={'trust','facts','user_turns'}
    if (type(data) is not dict or set(data) not in (base,base|{'focus','omitted_facts'})
            or data['trust']!='unverified_session_data'
            or type(data['facts']) is not list or len(data['facts'])>MAX_FACTS
            or type(data['user_turns']) is not list or len(data['user_turns'])>MAX_RETRIEVED):
        raise ValueError('SESSION_CONTEXT')
    if 'focus' in data:
        if data['focus'] is not None:
            fact_key(data['focus'])
        if (type(data['omitted_facts']) is not int or data['omitted_facts']<0
                or len(data['facts'])+data['omitted_facts']>MAX_FACTS):
            raise ValueError('SESSION_CONTEXT')
        if data['focus'] is not None and any(
                type(r) is not dict or type(r.get('key')) is not str
                or not (r['key']==data['focus'] or r['key'].startswith(data['focus']+'.'))
                for r in data['facts']):
            raise ValueError('SESSION_CONTEXT')
    keys=set()
    turns=set()
    for row in data['facts']:
        if type(row) is not dict or set(row)!={'key','value','revision','turn'}:
            raise ValueError('SESSION_CONTEXT')
        key=fact_key(row['key'])
        fact_value(row['value'])
        if key in keys or not turn_id(row['revision']) or not turn_id(row['turn']) or row['revision']>row['turn'] or row['turn'] in turns:
            raise ValueError('SESSION_CONTEXT')
        keys.add(key)
        turns.add(row['turn'])
    previous=0
    for row in data['user_turns']:
        if (type(row) is not dict or set(row)!={'turn','text'}
                or not turn_id(row['turn']) or row['turn']<=previous or row['turn'] in turns
                or type(row['text']) is not str or not 1<=len(row['text'])<=2048):
            raise ValueError('SESSION_CONTEXT')
        previous=row['turn']
        turns.add(previous)
    if len(encode(data['facts']))>FACT_BYTES or len(encode(data))>CONTEXT_BYTES:
        raise ValueError('SESSION_CONTEXT_SIZE')
    return data


@dataclass(frozen=True, slots=True)
class LearningPreview:
    """Immutable transient ticket, accepted only by its issuing instance."""
    source: str
    turn: int
    rows: tuple

    def public(self):
        return [{'key':key,'value':value,'span':[start,end],
                 'previous':previous,'revision':revision}
                for key,value,start,end,previous,revision in self.rows]


def reserved_fact_size(facts):
    # Reserve space to withdraw even a one-character value at the quota.
    return 2+max(0,len(facts)-1)+sum(
        max(len(encode(row)),
            len(encode({**row,'value':None,'turn':MAX_TURN,'revision':MAX_TURN})))
        for row in facts.values())


class SessionKnowledge:
    """Host-only writes; no automatic semantic extraction or disk storage."""
    def __init__(self):
        self.clear()

    def clear(self):
        self._turn=0
        self._facts={}
        self._events=[]
        self._pending=None

    def _next(self):
        if self._turn>=MAX_TURN:
            raise ValueError('SESSION_EVENT_LIMIT')
        return self._turn+1

    def remember_user(self,text):
        if type(text) is not str or not 1<=len(text)<=2048:
            raise ValueError('SESSION_TURN')
        turn=self._next()
        events=(self._events+[{'turn':turn,'text':text}])[-MAX_EVENTS:]
        while events and len(encode(events))>EVENT_BYTES:
            events.pop(0)
        self._events=events
        self._turn=turn
        self._pending=None

    def _prepare_facts(self, pairs, *, refresh=False):
        if type(refresh) is not bool:
            raise ValueError('FACT_BATCH')
        if type(pairs) is not list or not 1<=len(pairs)<=MAX_LEARN_FACTS:
            raise ValueError('FACT_BATCH')
        candidate=dict(self._facts)
        seen=set()
        result=[]
        turn=self._turn
        for pair in pairs:
            if type(pair) is not tuple or len(pair)!=2:
                raise ValueError('FACT_BATCH')
            key,value=pair
            fact_key(key)
            fact_value(value)
            if key in seen:
                raise ValueError('FACT_BATCH')
            seen.add(key)
            old=candidate.get(key)
            if old and old['value']==value and not refresh:
                result.append(dict(old))
                continue
            if turn>=MAX_TURN:
                raise ValueError('SESSION_EVENT_LIMIT')
            turn+=1
            row={'key':key,'value':value,'revision':old['revision']+1 if old else 1,'turn':turn}
            candidate[key]=row
            result.append(dict(row))
        if len(candidate)>MAX_FACTS or reserved_fact_size(candidate)>FACT_BYTES:
            raise ValueError('FACT_QUOTA')
        return candidate,turn,result

    def set_fact(self,key,value,*,refresh=False):
        return self.set_facts([(key,value)],refresh=refresh)[0]

    def set_facts(self,pairs,*,refresh=False):
        candidate,turn,rows=self._prepare_facts(pairs,refresh=refresh)
        self._facts=candidate
        self._turn=turn
        self._pending=None
        return rows

    def preview_learning(self,source,doc):
        self._pending=None
        rows=fact_candidates(source,doc)
        if not rows:
            return None
        _,_,planned=self._prepare_facts([(r['key'],r['value']) for r in rows])
        ticket=LearningPreview(source,self._turn,tuple(
            (r['key'],r['value'],*r['span'],self._facts.get(r['key'],{}).get('value'),p['revision'])
            for r,p in zip(rows,planned)))
        self._pending=ticket
        return ticket

    def cancel_learning(self,ticket):
        if ticket is self._pending:
            self._pending=None

    def commit_learning(self,ticket):
        if (type(ticket) is not LearningPreview or ticket is not self._pending
                or ticket.turn!=self._turn):
            raise ValueError('FACT_STALE')
        self._pending=None
        # No caller-supplied replacement pairs: apply the reviewed immutable rows.
        return self.set_facts([(r[0],r[1]) for r in ticket.rows])

    def get_fact(self,key):
        row=self._facts.get(fact_key(key))
        return dict(row) if row is not None and row['value'] is not None else None

    def forget(self,key):
        key=fact_key(key)
        old=self._facts.get(key)
        if old is None or old['value'] is None:
            raise ValueError('FACT_UNKNOWN')
        turn=self._next()
        self._facts[key]={**old,'value':None,'revision':old['revision']+1,'turn':turn}
        self._turn=turn
        self._pending=None

    def facts(self):
        return [dict(self._facts[k]) for k in sorted(self._facts) if self._facts[k]['value'] is not None]

    def checkpoint(self):
        """Explicit synthetic slot snapshot; excludes events and pending approvals."""
        return {'schema':1,'turn':self._turn,
                'slots':[dict(self._facts[k]) for k in sorted(self._facts)]}

    def restore_checkpoint(self, data):
        """Validate first, then import into a pristine session only."""
        if self._turn or self._facts or self._events or self._pending is not None:
            raise ValueError('CHECKPOINT_SESSION_NOT_EMPTY')
        if (type(data) is not dict or set(data)!={'schema','turn','slots'}
                or type(data['schema']) is not int or data['schema']!=1
                or type(data['turn']) is not int or not 0<=data['turn']<=MAX_TURN
                or type(data['slots']) is not list or len(data['slots'])>MAX_FACTS):
            raise ValueError('CHECKPOINT_SCHEMA')
        candidate={}
        seen_turns=set()
        for row in data['slots']:
            if type(row) is not dict or set(row)!={'key','value','revision','turn'}:
                raise ValueError('CHECKPOINT_SCHEMA')
            key=fact_key(row['key'])
            if row['value'] is not None:
                fact_value(row['value'])
            if (key in candidate or not turn_id(row['turn']) or not turn_id(row['revision'])
                    or not row['revision']<=row['turn']<=data['turn']
                    or row['turn'] in seen_turns):
                raise ValueError('CHECKPOINT_SCHEMA')
            candidate[key]=dict(row)
            seen_turns.add(row['turn'])
        if reserved_fact_size(candidate)>FACT_BYTES:
            raise ValueError('FACT_QUOTA')
        self._facts=candidate
        self._turn=data['turn']

    def adaptive_select(self,query,history,focus=None):
        if focus is not None:
            fact_key(focus)
        # Keep an intact recent suffix, never clip identifier or statement text.
        recent=list(history)
        while recent and len(encode(recent))>ADAPTIVE_HISTORY_BYTES:
            recent.pop(0)
        # The old user-only archive can recover relevant removed user turns.
        return recent,self.select(query,recent,adaptive=True,focus=focus)

    def select(self,query,history,*,adaptive=False,focus=None):
        if type(adaptive) is not bool or (not adaptive and focus is not None):
            raise ValueError('CONTEXT_POLICY')
        if focus is not None:
            fact_key(focus)
        # Exclude texts already in the recent window, including repeated text.
        recent={pair[0] for pair in history}
        q=terms(query)-STOP
        ranked=[]
        for row in self._events:
            if row['text'] in recent:
                continue
            overlap=len(q & (terms(row['text'])-STOP))
            if overlap:
                ranked.append((-overlap,-row['turn'],row))
        ranked.sort(key=lambda r:r[:2])
        facts=self.facts()
        selected=facts
        if adaptive:
            if focus is not None:
                selected=[r for r in facts if r['key']==focus or r['key'].startswith(focus+'.')]
            else:
                # Only prune when exactly one namespace matches. Preserve its
                # sibling attributes and goal/constraint slots in that namespace.
                # Ambiguous/no-match queries get all facts, not a silent guess.
                roots={r['key'].split('.')[0] for r in facts
                       if q & (terms(r['key']+' '+r['value'])-STOP)}
                if len(roots)==1:
                    root=next(iter(roots))
                    selected=[r for r in facts if r['key'].split('.')[0]==root]
        data={'trust':'unverified_session_data','facts':selected,'user_turns':[]}
        if adaptive:
            data.update(focus=focus,omitted_facts=len(facts)-len(selected))
        picked=[]
        seen=set()
        for _,_,row in ranked:
            if len(picked)>=MAX_RETRIEVED:
                break
            if row['text'] in seen:
                continue
            trial=sorted(picked+[dict(row)],key=lambda r:r['turn'])
            if len(encode({**data,'user_turns':trial}))<=CONTEXT_BYTES:
                picked=trial
                seen.add(row['text'])
        data['user_turns']=picked
        return validate_context(data)
