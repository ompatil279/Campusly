import tempfile, os, subprocess, sys, time, urllib.request
from contextlib import contextmanager


@contextmanager
def serve(port=8343):
    with tempfile.TemporaryDirectory() as tmp:
        url = f"http://127.0.0.1:{port}"
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "server:app",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            env={
                **os.environ,
                "DATABASE": tmp + "/test.db",
                "ORIGIN": url,
                "AI_KEY": "",
                "SMTP_HOST": "",
            },
        )
        try:
            for i in range(80):
                if proc.poll() != None:
                    raise RuntimeError("server stopped")
                try:
                    urllib.request.urlopen(url).close()
                    break
                except OSError:
                    time.sleep(0.1)
            yield url
        finally:
            proc.terminate()
            proc.wait()
