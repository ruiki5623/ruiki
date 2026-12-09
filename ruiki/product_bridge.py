"""Thread-safe desktop input bridge; at most one response per host input ticket."""
from queue import Queue
from threading import Lock
from .chat import MAX_TASK


class InputBridge:
    def __init__(self):
        self.events=Queue()
        self._lines=Queue(maxsize=1)
        self._lock=Lock()
        self._id=0
        self._pending=None
        self._closed=False

    def on_input(self,kind):
        if kind not in ('command','confirm'):
            raise ValueError('INPUT_KIND')
        with self._lock:
            if self._closed:
                return
            if self._pending is not None or not self._lines.empty():
                raise ValueError('INPUT_STATE')
            self._id+=1
            self._pending=(self._id,kind)
            self.events.put(('input',self._pending))

    def submit(self,ticket,text):
        with self._lock:
            if self._closed or ticket!=self._pending or self._pending is None:
                raise ValueError('INPUT_STALE')
            if type(text) is not str or not text.strip() or len(text)>MAX_TASK or '\r' in text or '\n' in text:
                raise ValueError('INPUT_TEXT')
            if self._pending[1]=='confirm' and text not in ('yes','no'):
                raise ValueError('CONFIRM_EXPLICIT')
            self._pending=None
            self._lines.put_nowait(text+'\n')

    def readline(self,limit):
        # A closed UI declines any pending approval, even if already queued
        # but not consumed. A previously consumed approval cannot be undone.
        with self._lock:
            if self._closed:
                return ''
        line=self._lines.get()
        with self._lock:
            if self._closed:
                return ''
        return line[:limit]

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed=True
            self._pending=None
            if self._lines.empty():
                self._lines.put_nowait('')

    def write(self,text):
        # Shell prints at most a bounded number of lines per input, no streaming
        # model output; UI drains this queue before offering the next input.
        if text:
            self.events.put(('output',text))
        return len(text)

    def flush(self):
        pass
