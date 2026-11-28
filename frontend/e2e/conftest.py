"""Real servers for the e2e tests: the FastAPI backend with an empty SQLite file
in a temporary folder, and the Streamlit site that talks to it, each on a free
port. Nothing here can point at the live site, so a test never changes real data.
"""

import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

FRONTEND = Path(__file__).parent.parent
BACKEND = FRONTEND.parent / "backend"
START_TIMEOUT = 120  # seconds; the first `uv run` may install the backend


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def wait_until_up(url: str, process: subprocess.Popen[bytes], log: Path) -> None:
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{url} stopped:\n{log.read_text()[-2000:]}")
        try:
            with urllib.request.urlopen(url, timeout=2) as reply:
                if reply.status == 200:
                    return
        except OSError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{url} did not answer in {START_TIMEOUT} s")


def start(
    command: list[str], cwd: Path, env: dict[str, str], log: Path
) -> subprocess.Popen[bytes]:
    with log.open("wb") as out:
        return subprocess.Popen(command, cwd=cwd, env=env, stdout=out, stderr=out)


@pytest.fixture(scope="session")
def base_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """Start both servers once for all e2e tests; stop them at the end."""
    folder = tmp_path_factory.mktemp("servers")
    api_port, web_port = free_port(), free_port()
    env = {k: v for k, v in os.environ.items() if not k.startswith("POSTHOG_")}
    env.pop("VIRTUAL_ENV", None)  # each project uses its own environment

    api_env = env | {
        "DATABASE_URL": f"sqlite:///{folder / 'e2e.db'}",
        "COVER_LOOKUP": "0",  # no calls to Open Library from tests
    }
    api_log = folder / "api.log"
    api = start(
        ["uv", "run", "uvicorn", "app.main:app", "--port", str(api_port)],
        BACKEND,
        api_env,
        api_log,
    )
    web_env = env | {"BACKEND_URL": f"http://127.0.0.1:{api_port}"}
    web_log = folder / "web.log"
    web = start(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "streamlit_app.py",
            "--server.port",
            str(web_port),
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ],
        FRONTEND,
        web_env,
        web_log,
    )
    try:
        wait_until_up(f"http://127.0.0.1:{api_port}/health", api, api_log)
        wait_until_up(f"http://127.0.0.1:{web_port}/_stcore/health", web, web_log)
        yield f"http://127.0.0.1:{web_port}"
    finally:
        for process in (web, api):
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


@pytest.fixture(autouse=True)
def patient_expect() -> None:
    """Streamlit redraws after each click; give it time on a slow CI machine."""
    from playwright.sync_api import expect

    expect.set_options(timeout=20_000)
