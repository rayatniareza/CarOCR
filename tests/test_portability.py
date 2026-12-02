import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from vehicle_ocr.child import OutputLimit, environment, run
from vehicle_ocr.store import Store


class ChildTests(unittest.TestCase):
    def call(self, code, data=b"", timeout=5, stdout_limit=1024, stderr_limit=1024):
        return run([sys.executable, "-B", "-c", code], data, environment(), timeout,
                   stdout_limit, stderr_limit)

    def test_binary_input_and_simultaneous_output(self):
        data = bytes(range(256)) * 2048
        status, stdout, stderr = self.call(
            "import os, sys; os.write(2, b'e' * 65536); "
            "sys.stdout.buffer.write(sys.stdin.buffer.read())",
            data, stdout_limit=len(data), stderr_limit=65536)
        self.assertEqual((status, stdout, stderr), (0, data, b"e" * 65536))

    def test_stdout_limit(self):
        with self.assertRaises(OutputLimit):
            self.call("import os; os.write(1, b'x' * 65536)")

    def test_stderr_limit(self):
        with self.assertRaises(OutputLimit):
            self.call("import os; os.write(2, b'x' * 65536)")

    def test_timeout_with_blocked_input(self):
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            self.call("import time; time.sleep(30)", b"x" * 1024**2, timeout=0.3)
        self.assertLess(time.monotonic() - start, 5)

    def test_early_exit(self):
        self.assertEqual(self.call("raise SystemExit(7)", b"x" * 1024**2), (7, b"", b""))

    def test_discard_stderr(self):
        self.assertEqual(self.call("import os; os.write(2, b'x' * 65536)", stderr_limit=0),
                         (0, b"", b""))

    @unittest.skipUnless(os.name == "nt", "Windows environment")
    def test_windows_runtime_environment(self):
        self.assertEqual(environment()["SystemRoot"], os.environ["SystemRoot"])
        self.assertNotIn("OCR_API_TOKEN", environment())


class StoreTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "results"

    def test_create_reopen_and_delete(self):
        store = Store(self.path)
        result = store.save({"synthetic": True})
        reopened = Store(self.path)
        self.assertEqual(reopened.get(result["documentId"]), result)
        self.assertTrue(reopened.delete(result["documentId"]))
        self.assertIsNone(store.get(result["documentId"]))

    @unittest.skipUnless(os.name == "nt", "Windows ACLs")
    def test_created_windows_acl(self):
        from vehicle_ocr.windows import check_private
        store = Store(self.path)
        check_private(self.path)
        check_private(store.path)

    @unittest.skipUnless(os.name == "nt", "Windows ACLs")
    def test_reject_shared_windows_directory_and_database(self):
        import ctypes
        from ctypes import wintypes as w
        from vehicle_ocr import windows

        set_security = windows._function(windows.security, "SetFileSecurityW",
                                         [w.LPCWSTR, w.DWORD, w.LPVOID])
        store = Store(self.path)
        for path in (store.path, self.path):
            with self.subTest(path=path.name):
                descriptor = w.LPVOID()
                # Keep full user access for cleanup, but add Everyone read access.
                sddl = f"D:P(A;;FA;;;{windows._user_sid()})(A;;FR;;;WD)"
                windows._check(windows._descriptor(sddl, 1, ctypes.byref(descriptor), None))
                try:
                    windows._check(set_security(str(path), 0x80000004, descriptor))
                finally:
                    windows._free(descriptor)
                with self.assertRaises(ValueError):
                    Store(self.path)

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_reject_shared_posix_paths(self):
        self.path.mkdir(mode=0o755)
        self.path.chmod(0o755)
        with self.assertRaises(ValueError):
            Store(self.path)
        self.path.chmod(0o700)
        store = Store(self.path)
        store.path.chmod(0o644)
        with self.assertRaises(ValueError):
            Store(self.path)


@unittest.skipUnless(os.name == "nt", "Windows Job Objects")
class WorkerLimitsTests(unittest.TestCase):
    def test_windows_worker_memory_limit(self):
        code = ("from vehicle_ocr.windows import limit_worker; limit_worker(); "
                "allocation = bytearray(600 * 1024**2)")
        status, stdout, stderr = run([sys.executable, "-B", "-c", code], b"", environment(),
                                    timeout=10, stdout_limit=1024, stderr_limit=8192)
        self.assertNotEqual(status, 0)
        self.assertIn(b"MemoryError", stderr)

    def test_windows_worker_starts(self):
        code = "from vehicle_ocr.windows import limit_worker; limit_worker(); print('bounded')"
        status, stdout, stderr = run([sys.executable, "-B", "-c", code], b"", environment(),
                                    timeout=10, stdout_limit=1024, stderr_limit=8192)
        self.assertEqual((status, stdout.strip(), stderr), (0, b"bounded", b""))
