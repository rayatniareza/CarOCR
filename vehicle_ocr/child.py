"""Read and write child pipes under a single deadline and output budget."""
import os
import queue
import selectors
import subprocess
from threading import Thread
import time


class OutputLimit(Exception):
    pass


def environment(**extra):
    """Minimal child environment, including Windows runtime requirements."""
    env = {"PATH": os.defpath}
    if os.name == "nt":
        for name in ("SystemRoot", "WINDIR", "TEMP", "TMP"):
            if name in os.environ:
                env[name] = os.environ[name]
    env.update(extra)
    return env


def run(argv, data, env, timeout, stdout_limit, stderr_limit=0):
    if os.name == "nt":
        return _run_windows(argv, data, env, timeout, stdout_limit, stderr_limit)
    return _run_posix(argv, data, env, timeout, stdout_limit, stderr_limit)


def _run_windows(argv, data, env, timeout, stdout_limit, stderr_limit):
    # Windows selectors support sockets, not anonymous subprocess pipes.
    deadline = time.monotonic() + timeout
    output = {"stdout": bytearray(), "stderr": bytearray()}
    finished = queue.Queue()

    def read(stream, name, limit):
        try:
            while chunk := os.read(stream.fileno(), 65536):
                if len(output[name]) + len(chunk) > limit:
                    raise OutputLimit
                output[name].extend(chunk)
        except Exception as exc:
            finished.put(exc)
        else:
            finished.put(None)

    def write(stream):
        try:
            pending = memoryview(data)
            while pending:
                pending = pending[os.write(stream.fileno(), pending[:65536]):]
        except BrokenPipeError:
            pass  # The child may exit before consuming all input.
        except Exception as exc:
            finished.put(exc)
            return
        finally:
            stream.close()
        finished.put(None)

    with subprocess.Popen(
        argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE if stderr_limit else subprocess.DEVNULL, env=env,
    ) as child:
        threads = [Thread(target=write, args=(child.stdin,), daemon=True),
                   Thread(target=read, args=(child.stdout, "stdout", stdout_limit), daemon=True)]
        if stderr_limit:
            threads.append(Thread(target=read, args=(child.stderr, "stderr", stderr_limit), daemon=True))
        try:
            for thread in threads:
                thread.start()
            for _ in threads:
                try:
                    error = finished.get(timeout=max(0, deadline - time.monotonic()))
                except queue.Empty:
                    raise subprocess.TimeoutExpired(argv, timeout) from None
                if error is not None:
                    raise error
            status = child.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            for thread in threads:
                if thread.ident is not None:
                    thread.join(timeout=1)
    return status, bytes(output["stdout"]), bytes(output["stderr"])


def _run_posix(argv, data, env, timeout, stdout_limit, stderr_limit):
    deadline = time.monotonic() + timeout
    with subprocess.Popen(
        argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE if stderr_limit else subprocess.DEVNULL,
        env=env,
    ) as child, selectors.DefaultSelector() as selector:
        output = {"stdout": bytearray(), "stderr": bytearray()}
        limits = {"stdout": stdout_limit, "stderr": stderr_limit}
        try:
            for name in ("stdout", "stderr"):
                stream = getattr(child, name)
                if stream is not None:
                    os.set_blocking(stream.fileno(), False)
                    selector.register(stream, selectors.EVENT_READ, name)
            pending = memoryview(data)
            if pending:
                os.set_blocking(child.stdin.fileno(), False)
                selector.register(child.stdin, selectors.EVENT_WRITE, "stdin")
            else:
                child.stdin.close()
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                for key, _ in selector.select(remaining):
                    name, stream = key.data, key.fileobj
                    try:
                        if name == "stdin":
                            try:
                                pending = pending[os.write(stream.fileno(), pending[:65536]):]
                            except BrokenPipeError:
                                pending = pending[:0]
                            if pending:
                                continue
                        else:
                            chunk = os.read(stream.fileno(), 65536)
                            if chunk:
                                if len(output[name]) + len(chunk) > limits[name]:
                                    raise OutputLimit
                                output[name].extend(chunk)
                                continue
                    except BlockingIOError:
                        continue
                    selector.unregister(stream)
                    stream.close()
            status = child.wait(timeout=max(0, deadline - time.monotonic()))
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
    return status, bytes(output["stdout"]), bytes(output["stderr"])
