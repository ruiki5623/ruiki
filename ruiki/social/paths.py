"""Create-only lab paths; not a sandbox against hostile concurrent local processes."""
import os
from pathlib import Path

def guarded(path):
    p = Path(path).absolute()
    for part in (p, *p.parents):
        try:
            st = part.lstat()
        except FileNotFoundError:
            continue
        if part.is_symlink() or getattr(st, "st_file_attributes", 0) & 0x400:
            raise ValueError("LINK_OR_REPARSE_POINT")
    p = p.resolve()
    parts = tuple(x.casefold() for x in p.parts)
    if any(x.endswith(".gguf") for x in parts) or any(parts[i:i+2] == ("r25", "models") for i in range(len(parts))):
        raise ValueError("BASELINE_PATH")
    return p

def create_bytes(path, data):
    path = guarded(path)
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
