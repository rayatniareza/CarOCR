"""Read and write child pipes under a single deadline and output budget."""
import os
import selectors
import subprocess
import time


class OutputLimit(Exception):
    pass


def run(argv, data, env, timeout, stdout_limit, stderr_limit=0):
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
