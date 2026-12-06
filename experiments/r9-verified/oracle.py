"""Host-owned pilot contracts; expected values do not use the candidate DAG."""
import json
import hashlib

CONTRACTS = {'scale': 'scale-v1', 'rpm': 'rpm-v1'}


def suite(skill):
    if skill == 'scale':
        return [({'length': ['mm', a], 'factor': ['ratio', b]},
                 {'uniform': True}, {'out': ['mm', a*b]})
                for a, b in [(1, 1), (12, 2), (7, 0.5), (3, 4), (25, 0.2)]]
    if skill == 'rpm':
        return [({'frequency': ['hz', f], 'pulses': ['ppr', p]},
                 {'tachometer': True}, {'out': ['rpm', 60*f/p]})
                for f, p in [(0, 1), (10, 2), (5, 3), (120, 4), (60, 1)]]
    raise ValueError('UNKNOWN_CONTRACT')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def hash_text(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()
