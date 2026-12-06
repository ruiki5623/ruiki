"""Explicit, scoped retrieval of local notes; output is data, not instructions."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import unicodedata

from .workspace import Workspace, key_check, MAX_NOTE_BYTES

MAX_SCOPE = 64
MAX_HITS = 8
MAX_BUDGET = 8192
MIN_BUDGET = 128


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def terms(text):
    normalized = unicodedata.normalize('NFD', text.casefold()).replace('đ', 'd')
    normalized = ''.join(c for c in normalized if unicodedata.category(c) != 'Mn')
    return set(re.findall(r'[^\W_]+', normalized))


def envelope(notes):
    return encode({'trust': 'unverified_user_notes', 'notes': notes})


@dataclass(frozen=True)
class Pin:
    key: str
    revision: int
    digest: str


@dataclass(frozen=True)
class Selection:
    owner: object
    pins: tuple[Pin, ...]
    budget: int
    size: int


class MemoryContext:
    """Trusted host API. Scope is exact keys, not model-controlled prefixes."""
    def __init__(self, workspace, allowed):
        if not isinstance(workspace, Workspace): raise ValueError('WORKSPACE')
        if type(allowed) not in (list, tuple) or len(allowed) > MAX_SCOPE: raise ValueError('SCOPE')
        for key in allowed: key_check(key)
        if len(set(allowed)) != len(allowed): raise ValueError('SCOPE')
        self._workspace = workspace
        self._scope = tuple(allowed)
        self._owner = object()

    def _note(self, key):
        row = self._workspace.core.db.execute('SELECT rev,body FROM user_note WHERE key=? AND deleted=0', (key,)).fetchone()
        if row is None: return None
        rev, body = row
        if type(rev) is not int or rev < 1 or type(body) is not str or not 1 <= len(body.encode('utf-8')) <= MAX_NOTE_BYTES:
            raise ValueError('NOTE_INTEGRITY')
        return {'key': key, 'revision': rev, 'body': body}

    def select(self, query, budget=2048, limit=4):
        if type(query) is not str or not 1 <= len(query) <= 256: raise ValueError('QUERY')
        query_terms = terms(query)
        if not 1 <= len(query_terms) <= 16: raise ValueError('QUERY')
        if type(budget) is not int or not MIN_BUDGET <= budget <= MAX_BUDGET: raise ValueError('BUDGET')
        if type(limit) is not int or not 1 <= limit <= MAX_HITS: raise ValueError('LIMIT')
        candidates = []
        with self._workspace.core.tx():
            for priority, key in enumerate(self._scope):
                note = self._note(key)
                if note is None: continue
                overlap = len(query_terms & terms(key + ' ' + note['body']))
                if overlap: candidates.append((-overlap, priority, note))
            candidates.sort(key=lambda x: x[:2])
            selected = []
            for _, _, note in candidates:
                if len(selected) == limit: break
                if len(envelope(selected + [note])) <= budget: selected.append(note)
            pins = tuple(Pin(n['key'], n['revision'], sha256(encode(n)).hexdigest()) for n in selected)
            return Selection(self._owner, pins, budget, len(envelope(selected)))

    def materialize(self, selection):
        if type(selection) is not Selection or selection.owner is not self._owner:
            raise ValueError('SCOPE')
        if type(selection.budget) is not int or not MIN_BUDGET <= selection.budget <= MAX_BUDGET or type(selection.pins) is not tuple or len(selection.pins) > MAX_HITS:
            raise ValueError('SELECTION')
        notes = []; seen = set()
        with self._workspace.core.tx():
            for pin in selection.pins:
                if type(pin) is not Pin or pin.key not in self._scope or pin.key in seen: raise ValueError('SCOPE')
                seen.add(pin.key)
                note = self._note(pin.key)
                if note is None or note['revision'] != pin.revision or sha256(encode(note)).hexdigest() != pin.digest:
                    raise ValueError('STALE_MEMORY')
                notes.append(note)
            data = envelope(notes)
            if len(data) != selection.size or len(data) > selection.budget: raise ValueError('BUDGET')
            return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', type=Path)
    p.add_argument('--query', required=True)
    p.add_argument('--allow', action='append', default=[])
    p.add_argument('--budget', type=int, default=2048)
    p.add_argument('--limit', type=int, default=4)
    a = p.parse_args()
    try:
        w = Workspace(a.path)
        try:
            ctx = MemoryContext(w, a.allow)
            selection = ctx.select(a.query, a.budget, a.limit)
            print(ctx.materialize(selection).decode('utf-8'))
        finally: w.close()
    except (ValueError, OSError, sqlite3.Error) as exc:
        p.exit(1, 'Rejected: '+str(exc)+'\n')


if __name__ == '__main__': main()
