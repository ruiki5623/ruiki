"""One foreground model client per product session; cancel only owned workers.

This is not a GPU scheduler or a server-side cancellation protocol. No task
is retried automatically, and no external model server is terminated.
"""
from contextlib import contextmanager
import subprocess
from threading import Event, Lock, local
from time import monotonic
from .foreground_r28 import foreground_slot


class TaskGate:
    def __init__(self):
        self._closed = Event()
        self._paused = Event()
        self._active = Lock()
        self._local = local()

    def close(self):
        self._closed.set()

    def pause(self):
        self._paused.set()

    def resume(self):
        # The desktop also waits for the input boundary and audio shutdown.
        if self._active.locked() or self._closed.is_set():
            return False
        self._paused.clear()
        return True

    def cancelled(self):
        stop = getattr(self._local, "stop", None)
        return self._closed.is_set() or self._paused.is_set() or (stop is not None and stop.is_set())

    @contextmanager
    def scope(self, stop):
        """Bind one optional caller's cancellation event to this thread only."""
        previous = getattr(self._local, "stop", None)
        self._local.stop = stop
        try:
            yield
        finally:
            self._local.stop = previous

    @contextmanager
    def slot(self):
        if self.cancelled():
            raise ValueError("MODEL_CANCELED")
        if not self._active.acquire(blocking=False):
            raise ValueError("MODEL_BUSY")
        try:
            if self.cancelled():
                raise ValueError("MODEL_CANCELED")
            with foreground_slot():
                yield
                if self.cancelled():
                    raise ValueError("MODEL_CANCELED")
        finally:
            self._active.release()


def run_owned_worker(args, body, timeout, *, cancelled, deadline_code, cwd=None):
    """A fixed caller-owned Python worker. Poll the cancellation event and reap.

    The backend may continue work after the client connection is disconnected.
    """
    if cancelled():
        raise ValueError("MODEL_CANCELED")
    deadline = monotonic() + timeout
    with subprocess.Popen(args, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, shell=False) as child:
        pending = body
        try:
            while True:
                if cancelled():
                    raise ValueError("MODEL_CANCELED")
                left = deadline - monotonic()
                if left <= 0:
                    raise ValueError(deadline_code)
                try:
                    out, err = child.communicate(input=pending, timeout=min(.1, left))
                    if cancelled():
                        raise ValueError("MODEL_CANCELED")
                    return subprocess.CompletedProcess(args, child.returncode, out, err)
                except subprocess.TimeoutExpired:
                    pending = None
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate()
