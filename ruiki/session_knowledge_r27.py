"""Bounded volatile user statements and explicit fact slots, not verified truth."""
import re
import unicodedata
from .memory import encode, terms

MAX_EVENTS = 32
EVENT_BYTES = 8192
MAX_FACTS = 8  # Includes tombstones, so revision history cannot grow unbounded.
FACT_BYTES = 1024
CONTEXT_BYTES = 1536
MAX_RETRIEVED = 3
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


def turn_id(n):
    return type(n) is int and 1<=n<=MAX_TURN


def validate_context(data):
    if (type(data) is not dict or set(data)!={'trust','facts','user_turns'}
            or data['trust']!='unverified_session_data'
            or type(data['facts']) is not list or len(data['facts'])>MAX_FACTS
            or type(data['user_turns']) is not list or len(data['user_turns'])>MAX_RETRIEVED):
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


class SessionKnowledge:
    """Host-only writes; no automatic semantic extraction or disk storage."""
    def __init__(self):
        self.clear()

    def clear(self):
        self._turn=0
        self._facts={}
        self._events=[]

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

    def set_fact(self,key,value):
        key=fact_key(key)
        value=fact_value(value)
        old=self._facts.get(key)
        if old and old['value']==value:
            return dict(old)
        if old is None and len(self._facts)>=MAX_FACTS:
            raise ValueError('FACT_QUOTA')
        turn=self._next()
        row={'key':key,'value':value,'revision':old['revision']+1 if old else 1,'turn':turn}
        candidate={**self._facts,key:row}
        if len(encode(list(candidate.values())))>FACT_BYTES:
            raise ValueError('FACT_QUOTA')
        self._facts=candidate
        self._turn=turn
        return dict(row)

    def forget(self,key):
        key=fact_key(key)
        old=self._facts.get(key)
        if old is None or old['value'] is None:
            raise ValueError('FACT_UNKNOWN')
        turn=self._next()
        self._facts[key]={**old,'value':None,'revision':old['revision']+1,'turn':turn}
        self._turn=turn

    def facts(self):
        return [dict(self._facts[k]) for k in sorted(self._facts) if self._facts[k]['value'] is not None]

    def select(self,query,history):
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
        data={'trust':'unverified_session_data','facts':self.facts(),'user_turns':[]}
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
