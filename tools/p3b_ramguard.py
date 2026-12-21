"""Run a command (Blender) while watching the machine's free memory; stop it when free RAM drops below a floor.

Used by tools/p3b_preview.py (--min-free-gb) and tools/p3b_pc_run.py on the owner's PC (i7-4790, 16 GB, HD 4600):
one render at a time, and a render never pushes Windows into swapping or a freeze.
"""
import ctypes
import subprocess
import sys
import time


def free_gb():
    """Free physical memory in GB (Windows: GlobalMemoryStatusEx; Linux: MemAvailable); nan when unknown."""
    if sys.platform == "win32":
        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / 2 ** 30
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 2 ** 20
    except OSError:
        pass
    return float("nan")


class LowMemory(RuntimeError):
    pass


def run(cmd, min_free_gb=0.0, poll=2.0, env=None, cwd=None):
    """-> (returncode, stdout, stderr, lowest free GB seen). Raises LowMemory (after stopping the process) when free RAM
    falls below min_free_gb; refuses to start when it is already below. min_free_gb <= 0 turns the guard off."""
    low = free_gb()
    if min_free_gb > 0 and low < min_free_gb:
        raise LowMemory("only %.1f GB free RAM before starting (floor %.1f GB): close other programs and try again"
                        % (low, min_free_gb))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=cwd,
                         encoding="utf-8", errors="replace")
    import threading
    out, err = [], []
    readers = [threading.Thread(target=lambda s, b: b.extend(s), args=(p.stdout, out), daemon=True),
               threading.Thread(target=lambda s, b: b.extend(s), args=(p.stderr, err), daemon=True)]
    for r in readers:
        r.start()
    while p.poll() is None:
        time.sleep(poll)
        g = free_gb()
        low = min(low, g)
        if min_free_gb > 0 and g < min_free_gb:
            p.kill()
            p.wait()
            for r in readers:
                r.join(5)
            raise LowMemory("stopped Blender: free RAM fell to %.1f GB (floor %.1f GB)" % (g, min_free_gb))
    for r in readers:
        r.join(5)
    return p.returncode, "".join(out), "".join(err), low
