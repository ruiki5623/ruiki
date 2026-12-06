"""Bounded Windows working-set sampling without an additional dependency.

Snapshot-based tree membership and summed working sets are estimates, not
unique physical memory or true peaks. Inaccessible/exited children make the
tree total unknown rather than silently undercounted.
"""
import sys

MAX_PROCESSES=16384
MAX_TREE=128

def descendants(parents,root):
    found={root}
    for _ in range(MAX_TREE):
        extra={pid for pid,parent in parents.items() if parent in found and pid not in found}
        if not extra:return sorted(found)
        found.update(extra)
        if len(found)>MAX_TREE:raise ValueError('PROCESS_TREE_LIMIT')
    raise ValueError('PROCESS_TREE_LIMIT')

def windows_tree_rss(roots):
    result={pid:None for pid in roots}
    if sys.platform!='win32':return result
    import ctypes as c
    from ctypes import wintypes as w
    size=c.c_size_t
    class Entry(c.Structure):
        _fields_=[('dwSize',w.DWORD),('cntUsage',w.DWORD),('th32ProcessID',w.DWORD),
                  ('th32DefaultHeapID',size),('th32ModuleID',w.DWORD),('cntThreads',w.DWORD),
                  ('th32ParentProcessID',w.DWORD),('pcPriClassBase',w.LONG),('dwFlags',w.DWORD),
                  ('szExeFile',w.WCHAR*260)]
    class Counters(c.Structure):
        _fields_=[('cb',w.DWORD),('PageFaultCount',w.DWORD)]+[(n,size) for n in
                  ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage',
                   'QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage',
                   'PagefileUsage','PeakPagefileUsage','PrivateUsage')]
    try:
        k=c.WinDLL('kernel32',use_last_error=True)
        ps=c.WinDLL('psapi',use_last_error=True)
        k.CreateToolhelp32Snapshot.argtypes=[w.DWORD,w.DWORD]
        k.CreateToolhelp32Snapshot.restype=w.HANDLE
        for name in ('Process32FirstW','Process32NextW'):
            fn=getattr(k,name);fn.argtypes=[w.HANDLE,c.POINTER(Entry)];fn.restype=w.BOOL
        k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE
        k.CloseHandle.argtypes=[w.HANDLE];k.CloseHandle.restype=w.BOOL
        ps.GetProcessMemoryInfo.argtypes=[w.HANDLE,c.POINTER(Counters),w.DWORD]
        ps.GetProcessMemoryInfo.restype=w.BOOL
        snap=k.CreateToolhelp32Snapshot(2,0)
        if snap in (None,c.c_void_p(-1).value):return result
        parents={}
        try:
            entry=Entry();entry.dwSize=c.sizeof(entry)
            ok=k.Process32FirstW(snap,c.byref(entry))
            while ok:
                parents[entry.th32ProcessID]=entry.th32ParentProcessID
                if len(parents)>MAX_PROCESSES:return result
                ok=k.Process32NextW(snap,c.byref(entry))
            if c.get_last_error()!=18:return result # ERROR_NO_MORE_FILES
        finally:k.CloseHandle(snap)
        def rss(pid):
            handle=k.OpenProcess(0x1000,False,pid) # QUERY_LIMITED_INFORMATION
            if not handle:return None
            try:
                counters=Counters();counters.cb=c.sizeof(counters)
                return counters.WorkingSetSize if ps.GetProcessMemoryInfo(handle,c.byref(counters),counters.cb) else None
            finally:k.CloseHandle(handle)
        for root in roots:
            if root not in parents:continue
            try:
                values=[rss(pid) for pid in descendants(parents,root)]
                if all(v is not None for v in values):result[root]=sum(values)
            except ValueError:pass
    except (AttributeError,OSError,ValueError):pass
    return result
