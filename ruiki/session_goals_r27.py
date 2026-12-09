"""Session-only numeric goal criteria evaluated from owner-reported observations.

No sensor attestation, automatic execution, semantic success or persistent store.
Uses the existing bounded, revisioned SessionKnowledge slots.
"""
from decimal import Decimal
import operator
import re
from .session_knowledge_r27 import SessionKnowledge

PART=r'[a-z][a-z0-9_-]{0,15}'
METRIC=re.compile(r'('+PART+r')\.('+PART+r')')
GOAL_KEY=re.compile(r'('+PART+r')\.goal\.('+PART+r')')
OPS={'<':operator.lt,'<=':operator.le,'=':operator.eq,'>=':operator.ge,'>':operator.gt}
NUMBER=re.compile(r'[+-]?[0-9]{1,12}(?:\.[0-9]{1,6})?')
UNIT=re.compile(r'(?:[A-Za-z][A-Za-z0-9/^-]{0,11}|°C|°F|%)')


def metric_parts(metric):
    if type(metric) is not str or not (m:=METRIC.fullmatch(metric)):
        raise ValueError('GOAL_METRIC')
    return m.groups()


def number(text):
    if type(text) is not str or NUMBER.fullmatch(text) is None:
        raise ValueError('GOAL_NUMBER')
    return Decimal(text)


def unit(text):
    if type(text) is not str or UNIT.fullmatch(text) is None:
        raise ValueError('GOAL_UNIT')
    return text


def criterion(text):
    parts=text.split()
    if len(parts)!=3 or parts[0] not in OPS:
        raise ValueError('GOAL_CRITERION')
    op,value,u=parts
    return op,number(value),unit(u)


def observation(text):
    parts=text.split()
    if len(parts)!=2:
        raise ValueError('GOAL_OBSERVATION')
    value,u=parts
    return number(value),unit(u)


def require_knowledge(knowledge):
    if not isinstance(knowledge,SessionKnowledge):
        raise ValueError('GOAL_CONTEXT')


def declare(knowledge, metric, expression):
    require_knowledge(knowledge)
    root,name=metric_parts(metric)
    criterion(expression)
    return knowledge.set_fact(root+'.goal.'+name,' '.join(expression.split()))


def observe(knowledge, metric, expression):
    require_knowledge(knowledge)
    root,name=metric_parts(metric)
    obs,u=observation(expression)
    goal=knowledge.get_fact(root+'.goal.'+name)
    if goal is None:
        raise ValueError('GOAL_UNKNOWN')
    _,_,expected=criterion(goal['value'])
    if u!=expected:
        raise ValueError('GOAL_UNIT_MISMATCH')
    # Same value observed again is a new report, unlike an idempotent fact write.
    return knowledge.set_fact(root+'.obs.'+name,' '.join(expression.split()),refresh=True)


def assess(knowledge, subject=None):
    require_knowledge(knowledge)
    if subject is not None and (type(subject) is not str or re.fullmatch(PART,subject) is None):
        raise ValueError('GOAL_SUBJECT')
    groups={}
    for goal in knowledge.facts():
        m=GOAL_KEY.fullmatch(goal['key'])
        if m is None:
            continue
        root,name=m.groups()
        if subject is not None and root!=subject:
            continue
        obs=knowledge.get_fact(root+'.obs.'+name)
        row={'metric':root+'.'+name,'criterion':goal['value'],
             'goal_revision':goal['revision'],'goal_turn':goal['turn'],
             'observation':None if obs is None else obs['value'],
             'observation_revision':None if obs is None else obs['revision'],
             'observation_turn':None if obs is None else obs['turn'],
             'state':'UNKNOWN','reason':'MISSING_OBSERVATION'}
        try:
            op,target,u=criterion(goal['value'])
            if obs is not None:
                value,ou=observation(obs['value'])
                if ou!=u:
                    row['reason']='UNIT_MISMATCH'
                elif obs['turn']<=goal['turn']:
                    row['reason']='OBSERVATION_PREDATES_CRITERION'
                else:
                    row['state']='MET_REPORTED' if OPS[op](value,target) else 'VIOLATED_REPORTED'
                    row['reason']='NUMERIC_COMPARISON'
        except ValueError:
            row['reason']='INVALID_REPORTED_SLOT'
        groups.setdefault(root,[]).append(row)
    result=[]
    for root,rows in sorted(groups.items()):
        states={r['state'] for r in rows}
        state=('VIOLATED_REPORTED' if 'VIOLATED_REPORTED' in states else
               'UNKNOWN' if 'UNKNOWN' in states else 'MET_REPORTED')
        result.append({'subject':root,'state':state,'criteria':rows,
                       'matched':sum(r['state']=='MET_REPORTED' for r in rows),
                       'total':len(rows),'completion_verified':False})
    return {'trust':'unverified_user_reports','groups':result,
            'state':'NO_CRITERIA' if not result else 'ASSESSED_REPORTED_VALUES',
            'external_truth_verified':False,'execution_authorized':False}
