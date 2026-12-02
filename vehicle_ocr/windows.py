"""Small stdlib-only Windows security and worker-resource primitives."""
import ctypes
from ctypes import wintypes as w
from pathlib import Path


kernel = ctypes.WinDLL("kernel32", use_last_error=True)
security = ctypes.WinDLL("advapi32", use_last_error=True)


def _function(dll, name, args, result=w.BOOL):
    function = getattr(dll, name)
    function.argtypes = args
    function.restype = result
    return function


_close = _function(kernel, "CloseHandle", [w.HANDLE])
_free = _function(kernel, "LocalFree", [w.HLOCAL], w.HLOCAL)
_process = _function(kernel, "GetCurrentProcess", [], w.HANDLE)
_open_token = _function(security, "OpenProcessToken", [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)])
_token_info = _function(security, "GetTokenInformation",
                        [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD)])
_sid_text = _function(security, "ConvertSidToStringSidW", [w.LPVOID, ctypes.POINTER(w.LPVOID)])
_descriptor = _function(security, "ConvertStringSecurityDescriptorToSecurityDescriptorW",
                       [w.LPCWSTR, w.DWORD, ctypes.POINTER(w.LPVOID), w.LPVOID])
_create_directory = _function(kernel, "CreateDirectoryW", [w.LPCWSTR, w.LPVOID])
_get_security = _function(security, "GetNamedSecurityInfoW",
                         [w.LPCWSTR, ctypes.c_int, w.DWORD, ctypes.POINTER(w.LPVOID), w.LPVOID,
                          ctypes.POINTER(w.LPVOID), w.LPVOID, ctypes.POINTER(w.LPVOID)], w.DWORD)
_get_ace = _function(security, "GetAce", [w.LPVOID, w.DWORD, ctypes.POINTER(w.LPVOID)])


def _check(success):
    if not success:
        raise ctypes.WinError(ctypes.get_last_error())


def _sid_string(sid):
    text = w.LPVOID()
    _check(_sid_text(sid, ctypes.byref(text)))
    try:
        return ctypes.wstring_at(text)
    finally:
        _free(text)


def _user_sid():
    token = w.HANDLE()
    _check(_open_token(_process(), 0x0008, ctypes.byref(token)))  # TOKEN_QUERY
    try:
        size = w.DWORD()
        _token_info(token, 1, None, 0, ctypes.byref(size))  # TokenUser
        buffer = ctypes.create_string_buffer(size.value)
        _check(_token_info(token, 1, buffer, size, ctypes.byref(size)))
        return _sid_string(ctypes.cast(buffer, ctypes.POINTER(w.LPVOID))[0])
    finally:
        _close(token)


class _SecurityAttributes(ctypes.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", w.LPVOID), ("inherit", w.BOOL)]


class _Acl(ctypes.Structure):
    _fields_ = [("revision", w.BYTE), ("reserved", w.BYTE), ("size", w.WORD),
                ("count", w.WORD), ("reserved2", w.WORD)]


def create_private_directory(directory):
    """Create atomically with a protected, inheritable user+SYSTEM DACL."""
    descriptor = w.LPVOID()
    sddl = f"D:P(A;OICI;FA;;;{_user_sid()})(A;OICI;FA;;;SY)"
    _check(_descriptor(sddl, 1, ctypes.byref(descriptor), None))
    try:
        attributes = _SecurityAttributes(ctypes.sizeof(_SecurityAttributes), descriptor, False)
        if not _create_directory(str(Path(directory).absolute()), ctypes.byref(attributes)):
            error = ctypes.get_last_error()
            if error != 183:  # ERROR_ALREADY_EXISTS; caller still validates it.
                raise ctypes.WinError(error)
    finally:
        _free(descriptor)


def check_private(path):
    """Fail closed for reparse points, missing DACLs, or other principals."""
    path = Path(path)
    if path.lstat().st_file_attributes & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
        raise ValueError("Result paths must not be Windows reparse points")
    owner, acl, descriptor = w.LPVOID(), w.LPVOID(), w.LPVOID()
    error = _get_security(str(path.absolute()), 1, 0x00000005, ctypes.byref(owner), None,
                          ctypes.byref(acl), None, ctypes.byref(descriptor))
    if error:
        raise ctypes.WinError(error)
    try:
        trusted = {_user_sid(), "S-1-5-18"}  # Current user and LocalSystem only.
        if not owner or _sid_string(owner) not in trusted or not acl:
            raise ValueError("Result path must have a private Windows owner and DACL")
        for index in range(ctypes.cast(acl, ctypes.POINTER(_Acl)).contents.count):
            ace = w.LPVOID()
            _check(_get_ace(acl, index, ctypes.byref(ace)))
            # Only simple ACCESS_ALLOWED_ACE entries to trusted SIDs are accepted.
            if ctypes.c_ubyte.from_address(ace.value).value != 0 or _sid_string(ace.value + 8) not in trusted:
                raise ValueError("Result path ACL must grant access only to the current user and SYSTEM")
    finally:
        _free(descriptor)


class _BasicLimits(ctypes.Structure):
    _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
                ("flags", w.DWORD), ("min_working_set", ctypes.c_size_t),
                ("max_working_set", ctypes.c_size_t), ("active_processes", w.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", w.DWORD), ("scheduling", w.DWORD)]


class _IoCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in (
        "read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [("basic", _BasicLimits), ("io", _IoCounters),
                ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
                ("peak_process_memory", ctypes.c_size_t), ("peak_job_memory", ctypes.c_size_t)]


def limit_worker():
    """Bound worker CPU time and committed memory; failure aborts the worker."""
    create_job = _function(kernel, "CreateJobObjectW", [w.LPVOID, w.LPCWSTR], w.HANDLE)
    set_limits = _function(kernel, "SetInformationJobObject", [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD])
    assign = _function(kernel, "AssignProcessToJobObject", [w.HANDLE, w.HANDLE])
    job = create_job(None, None)
    _check(job)
    try:
        limits = _ExtendedLimits()
        limits.basic.process_time = 8 * 10_000_000  # 100-nanosecond units.
        limits.basic.flags = 0x00000002 | 0x00000100  # PROCESS_TIME | PROCESS_MEMORY
        limits.process_memory = 512 * 1024**2
        _check(set_limits(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        _check(assign(job, _process()))
    finally:
        # The job remains associated with this process until it exits.
        _close(job)
