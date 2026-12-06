"""Restricted legacy MCP stdio pilot, for trusted host-configured servers only."""
import base64
import hashlib
import json
import queue
import subprocess
import threading
from dataclasses import dataclass
from ..adapter import strict_json

VERSION = '2025-06-18'
LIMIT = 16384
TOOL = 'inspect_fixture'


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


@dataclass(frozen=True)
class Evidence:
    target_sha256: str
    provider_name: str
    provider_version: str
    output_sha256: str
    text: str
    trusted: bool = False


class Provider:
    def __init__(self, command, deadline=3):
        # Command is deployment configuration, never model-controlled.
        if type(command) is not tuple or not command or any(type(x) is not str or not x for x in command):
            raise ValueError('CONFIG')
        if type(deadline) not in (int, float) or not .1 <= deadline <= 30:
            raise ValueError('DEADLINE')
        self.command, self.deadline = command, deadline

    def inspect(self, artifact, expected_sha256, approved, tool=TOOL):
        if approved is not True: raise ValueError('APPROVAL')
        if tool != TOOL: raise ValueError('TOOL_DENIED')
        if type(artifact) is not bytes or not 1 <= len(artifact) <= 4096: raise ValueError('ARTIFACT_SIZE')
        digest = hashlib.sha256(artifact).hexdigest()
        if digest != expected_sha256: raise ValueError('ARTIFACT_CHANGED')
        p = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, shell=False)
        result = queue.Queue(maxsize=1)

        def exchange():
            def send(method, params, ident=None):
                message = dict(jsonrpc='2.0', method=method, params=params)
                if ident is not None: message['id'] = ident
                data = wire(message)+b'\n'
                if len(data)>LIMIT: raise ValueError('REQUEST_SIZE')
                p.stdin.write(data); p.stdin.flush()
                if ident is None: return None
                raw = p.stdout.readline(LIMIT+1)
                if len(raw)>LIMIT: raise ValueError('RESPONSE_SIZE')
                if not raw.endswith(b'\n'): raise ValueError('FRAME')
                doc = strict_json(raw)
                if type(doc) is not dict or doc.get('jsonrpc')!='2.0' or type(doc.get('id')) is not int or doc['id']!=ident or set(doc)!={'jsonrpc','id','result'} or type(doc['result']) is not dict:
                    raise ValueError('RPC')
                return doc['result']
            try:
                init = send('initialize', dict(protocolVersion=VERSION, capabilities={}, clientInfo=dict(name='ruiki', version='0.1')), 1)
                if init.get('protocolVersion')!=VERSION or type(init.get('capabilities')) is not dict or 'tools' not in init['capabilities']:
                    raise ValueError('PROTOCOL')
                info=init.get('serverInfo')
                if type(info) is not dict or any(type(info.get(k)) is not str or not 1<=len(info[k])<=128 for k in ('name','version')):
                    raise ValueError('PROVIDER_ID')
                send('notifications/initialized', {})
                catalog=send('tools/list', {}, 2)
                tools=catalog.get('tools')
                if type(tools) is not list or len(tools)>64 or catalog.get('nextCursor'):
                    raise ValueError('CATALOG')
                names=[t.get('name') for t in tools if type(t) is dict]
                if names.count(TOOL)!=1: raise ValueError('CATALOG')
                reply=send('tools/call', dict(name=TOOL, arguments=dict(data=base64.b64encode(artifact).decode(),sha256=digest)),3)
                if reply.get('isError',False) is not False: raise ValueError('TOOL_ERROR')
                blocks=reply.get('content')
                if type(blocks) is not list or len(blocks)!=1 or type(blocks[0]) is not dict or blocks[0].get('type')!='text' or type(blocks[0].get('text')) is not str:
                    raise ValueError('CONTENT')
                text=blocks[0]['text']
                if not 1<=len(text.encode())<=4096: raise ValueError('CONTENT_SIZE')
                result.put(Evidence(digest,info['name'],info['version'],hashlib.sha256(wire(reply)).hexdigest(),text))
            except (ValueError,OSError) as exc: result.put(exc)
            except Exception: result.put(ValueError('TRANSPORT'))

        t = threading.Thread(target=exchange, daemon=True)
        t.start()
        try:
            try: value = result.get(timeout=self.deadline)
            except queue.Empty as exc: raise ValueError('PROVIDER_DEADLINE') from exc
            if isinstance(value, Exception): raise value
            return value
        finally:
            # Direct child only; not an OS sandbox or process-tree guarantee.
            if p.poll() is None: p.kill()
            p.wait(timeout=2)
            t.join(timeout=2)
            p.stdin.close(); p.stdout.close()
