"""Windows session-local signal: foreground model clients outrank RAEE.

No process enumeration, file writes, global services or external model control.
RAEE checks the signal without keeping it; foreground never waits for RAEE.
"""
from contextlib import contextmanager
import os

NAME = r"Local\Ruiki.R28.ForegroundModel"
WAIT_OBJECT_0, WAIT_ABANDONED, WAIT_TIMEOUT = 0, 0x80, 0x102


def _api():
    import ctypes as ct
    from ctypes import wintypes as wt
    api=ct.WinDLL('kernel32',use_last_error=True)
    api.CreateMutexW.argtypes=[ct.c_void_p,wt.BOOL,wt.LPCWSTR]
    api.CreateMutexW.restype=wt.HANDLE
    api.OpenMutexW.argtypes=[wt.DWORD,wt.BOOL,wt.LPCWSTR]
    api.OpenMutexW.restype=wt.HANDLE
    api.WaitForSingleObject.argtypes=[wt.HANDLE,wt.DWORD]
    api.WaitForSingleObject.restype=wt.DWORD
    for name in ('ReleaseMutex','CloseHandle'):
        fn=getattr(api,name)
        fn.argtypes=[wt.HANDLE]
        fn.restype=wt.BOOL
    return api,ct


@contextmanager
def foreground_slot():
    if os.name!='nt':
        yield
        return
    api,ct=_api()
    handle=api.CreateMutexW(None,False,NAME)
    if not handle:
        raise ValueError('FOREGROUND_GATE_UNAVAILABLE')
    acquired=False
    try:
        state=api.WaitForSingleObject(handle,0)
        acquired=state in (WAIT_OBJECT_0,WAIT_ABANDONED)
        if not acquired:
            raise ValueError('MODEL_BUSY' if state==WAIT_TIMEOUT else 'FOREGROUND_GATE_UNAVAILABLE')
        yield
    finally:
        if acquired:
            api.ReleaseMutex(handle)
        api.CloseHandle(handle)


def foreground_busy():
    """RAEE admission is conservative: unavailable telemetry means busy."""
    if os.name!='nt':
        return True
    try:
        api,ct=_api()
        handle=api.OpenMutexW(0x00100001,False,NAME)  # SYNCHRONIZE | MUTEX_MODIFY_STATE
        if not handle:
            return ct.get_last_error()!=2  # no named object is the idle case
        try:
            state=api.WaitForSingleObject(handle,0)
            if state in (WAIT_OBJECT_0,WAIT_ABANDONED):
                return not bool(api.ReleaseMutex(handle))
            return True
        finally:
            api.CloseHandle(handle)
    except (OSError,AttributeError):
        return True
