"""Local OS job leases. Never unlink the lock files while jobs may be running."""
import errno
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import threading
import time

if os.name == "nt":
    import ctypes
    from ctypes import wintypes
    import msvcrt

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    _kernel.OpenProcess.restype = wintypes.HANDLE
    _kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    _kernel.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    _kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    _kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
    _kernel.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    _kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)

    class _BasicJobLimits(ctypes.Structure):
        _fields_ = [("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                    ("flags", wintypes.DWORD), ("min_working_set", ctypes.c_size_t),
                    ("max_working_set", ctypes.c_size_t), ("active_processes", wintypes.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]

    class _JobLimits(ctypes.Structure):
        _fields_ = [("basic", _BasicJobLimits), ("io", ctypes.c_ulonglong * 6), ("memory", ctypes.c_size_t * 4)]
else:
    import fcntl

GPU_LOCK = Path(__file__).resolve().parents[1] / "out" / ".gpu.lock"
GPU_TOKEN = "BOUNCE_GPU_LEASE"
PROJECT_TOKEN = "BOUNCE_PROJECT_LEASE"
STOPPED = "Stopped, partial frames kept. Rerun to resume."


class LockBusy(RuntimeError):
    pass


def _process_start(pid):
    if pid <= 0:
        return None
    if os.name == "nt":
        handle = _kernel.OpenProcess(0x100000 | 0x1000, False, pid)
        if not handle:
            return None
        try:
            times = [wintypes.FILETIME() for unused in range(4)]
            if _kernel.WaitForSingleObject(handle, 0) == 258 and _kernel.GetProcessTimes(
                    handle, *(ctypes.byref(value) for value in times)):
                return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            _kernel.CloseHandle(handle)
        return None
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return fields[19] if fields[0] != "Z" else None
    except (OSError, IndexError):
        if Path("/proc/self/stat").exists():
            return None
        info = subprocess.run(["ps", "-o", "stat=", "-o", "lstart=", "-p", str(pid)],
                              capture_output=True, text=True).stdout.strip().split(maxsplit=1)
        return info[1] if len(info) == 2 and not info[0].startswith("Z") else None


def _try_lock(file):
    try:
        if os.name == "nt":
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise
        return False
    return True


def _metadata(file):
    file.seek(1)
    try:
        data = json.loads(file.read())
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def status(path):
    """Probe the OS lock without creating the file or exposing its delegation token."""
    try:
        with open(path, "r+b", buffering=0) as file:
            if _try_lock(file):
                return {"state": "free"}
            data = _metadata(file)
            data.pop("token", None)
            began = data.get("started_at")
            return dict(data, state="held", age=max(0, int(time.time() - began))
                        if isinstance(began, (int, float)) and 0 <= began < float("inf") else None)
    except FileNotFoundError:
        return {"state": "free"}


def describe(info):
    if info["state"] == "free":
        return "free"
    age = f" for {info['age']} s" if info.get("age") is not None else ""
    return f"held by PID {info.get('pid', '?')} running {info.get('command', 'another job')}{age}"


class JobLock:
    heartbeat_interval = 5

    def __init__(self, path, command):
        self.path = Path(path)
        self.command = command
        self._file = None

    def acquire(self, timeout=0):
        if self._file is not None:
            raise RuntimeError("This job lock is already acquired.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + timeout
        while True:
            fd = os.open(self.path, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
            file = os.fdopen(fd, "r+b", buffering=0)
            try:
                if _try_lock(file):
                    self._file = file
                    break
            finally:
                if self._file is not file:
                    file.close()
            if time.monotonic() >= deadline:
                info = status(self.path)
                if info["state"] == "free":
                    raise LockBusy(f"{self.path.name} just became free. Rerun your command to try again.")
                raise LockBusy(f"{self.path.name} is {describe(info)}. Wait for that job to finish, then rerun.")
            time.sleep(min(0.05, max(0, deadline - time.monotonic())))
        try:
            now = time.time()
            self._info = dict(pid=os.getpid(), process_start=_process_start(os.getpid()), hostname=socket.gethostname(),
                              command=self.command, started_at=now, heartbeat=now, token=secrets.token_hex(24))
            self._write(self._info)
            self._stop = threading.Event()
            self._thread = threading.Thread(target=self._heartbeat, daemon=True)
            self._thread.start()
        except BaseException:
            self._file.close()
            self._file = None
            raise
        return self

    def _write(self, data):
        self._file.seek(0)
        self._file.write(b" " + json.dumps(data).encode())
        self._file.truncate()

    def _heartbeat(self):
        while not self._stop.wait(self.heartbeat_interval):
            try:
                self._write(dict(self._info, heartbeat=time.time()))
            except OSError:
                return

    def child_token(self):
        if self._file is None:
            raise RuntimeError("Acquire the job lock before delegating it.")
        return self._info["token"]

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *exc):
        try:
            self._stop.set()
            self._thread.join()
            self._write({})
        finally:
            self._file.close()
            self._file = None


def accepts_child(path, token):
    """A token only works for a direct child of the current live OS lock owner."""
    if not token:
        return False
    try:
        with open(path, "r+b", buffering=0) as file:
            for _attempt in range(3):
                if _try_lock(file):
                    return False
                data = _metadata(file)
                if data:
                    break
                time.sleep(0.01)
            pid = os.getppid()
            start = _process_start(pid)
            return (start is not None and data.get("pid") == pid and data.get("process_start") == start and
                    data.get("hostname") == socket.gethostname() and data.get("token") == token and
                    not _try_lock(file) and _metadata(file).get("token") == token)
    except FileNotFoundError:
        return False


def interrupt_signals():
    def interrupted(signum, frame):
        raise KeyboardInterrupt

    for sig in (signal.SIGTERM, getattr(signal, "SIGBREAK", None)):
        if sig is not None:
            signal.signal(sig, interrupted)


def _child_job(child):
    handle = _kernel.CreateJobObjectW(None, None)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    limits = _JobLimits()
    limits.basic.flags = 0x2000
    if (_kernel.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)) and
            _kernel.AssignProcessToJobObject(handle, int(child._handle))):
        return handle
    error = ctypes.get_last_error()
    _kernel.CloseHandle(handle)
    if child.poll() is None:
        raise ctypes.WinError(error)
    return None


def run_child(cmd, *, stop=None, capture=False, **kwargs):
    """Wait for children to stop before releasing the pipeline's leases."""
    options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    if capture:
        options.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace")
    if stop is not None and stop.is_set():
        raise KeyboardInterrupt
    with subprocess.Popen(cmd, **options, **kwargs) as child:
        job = None
        try:
            if os.name == "nt":
                job = _child_job(child)
            while True:
                if stop is not None and stop.is_set():
                    raise KeyboardInterrupt
                try:
                    stdout, stderr = child.communicate(timeout=0.2)
                    return subprocess.CompletedProcess(cmd, child.returncode, stdout, stderr)
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            if child.poll() is None:
                if os.name == "nt":
                    if job:
                        _kernel.CloseHandle(job)
                        job = None
                    else:
                        subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], capture_output=True)
                    if child.poll() is None:
                        child.kill()
                else:
                    try:
                        os.killpg(child.pid, signal.SIGTERM)
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
            child.wait()
            raise
        finally:
            if job:
                _kernel.CloseHandle(job)
