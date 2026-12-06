"""R8 host request boundary; local trusted host owns guards, not the model."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'r6-retrieval'), str(ROOT / 'r7-local-model')]
from retrieval import SearchRuntime, Value, valid_id, match_query
from kernel import validate_value
from adapter import LocalModel, dispatch, strict_json


def run_request(runtime, model, raw, trusted_guards):
    if type(raw) is not bytes or not 1 <= len(raw) <= 16384:
        raise ValueError('HOST_SIZE')
    doc = strict_json(raw)
    if type(doc) is not dict or set(doc) != {'task', 'query', 'domain', 'inputs'}:
        raise ValueError('HOST_SCHEMA')
    if type(doc['task']) is not str or not 1 <= len(doc['task']) <= 2048:
        raise ValueError('TASK')
    match_query(doc['query'])
    if not valid_id(doc['domain']): raise ValueError('DOMAIN')
    if type(doc['inputs']) is not dict or not 1 <= len(doc['inputs']) <= 64:
        raise ValueError('INPUTS')
    values = {}
    for name, value in doc['inputs'].items():
        if not valid_id(name) or type(value) is not dict or set(value) != {'kind', 'number'} or type(value['kind']) is not str:
            raise ValueError('INPUT_SCHEMA')
        values[name] = validate_value(Value(value['kind'], value['number']))
    if type(trusted_guards) is not dict or any(k not in {'calibrated','uniform','tachometer'} or type(v) is not bool for k,v in trusted_guards.items()):
        raise ValueError('HOST_GUARDS')
    return dispatch(runtime, model, doc['task'], doc['query'], doc['domain'], values, dict(trusted_guards))
