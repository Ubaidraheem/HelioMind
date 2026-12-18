"""Portable project commands; GNU Make delegates here without shell-specific syntax."""

from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path
from types import FrameType

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def executable(name: str) -> str:
    command = shutil.which(f"{name}.cmd" if os.name == "nt" and name == "npm" else name)
    if command is None:
        raise FileNotFoundError(f"{name} is required on PATH. See README.md prerequisites.")
    return command


def run(command: list[str], cwd: Path) -> None:
    print(f"[{cwd.name}] {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def python_command(*arguments: str) -> list[str]:
    return [executable("uv"), "run", "--locked", *arguments]


def stop_process(process: subprocess.Popen[bytes]) -> None:
    """Stop a development process and its watchers, without leaving orphan servers."""
    if process.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def dev() -> int:
    api_port = os.environ.get("HELIOMIND_API_PORT", "8000")
    web_port = os.environ.get("HELIOMIND_WEB_PORT", "5173")
    commands = [
        (
            python_command(
                "uvicorn",
                "app.main:app",
                "--reload",
                "--reload-dir",
                "app",
                "--host",
                "127.0.0.1",
                "--port",
                api_port,
            ),
            BACKEND,
        ),
        ([executable("npm"), "run", "dev", "--", "--port", web_port], FRONTEND),
    ]
    processes: list[subprocess.Popen[bytes]] = []
    shutdown_requested = False

    def request_shutdown(signum: int, frame: FrameType | None) -> None:
        nonlocal shutdown_requested
        shutdown_requested = True

    handled_signals = [signal.SIGINT, signal.SIGTERM]
    if sys.platform == "win32":
        handled_signals.append(signal.SIGBREAK)
    previous_handlers = {item: signal.signal(item, request_shutdown) for item in handled_signals}
    try:
        for command, cwd in commands:
            processes.append(
                subprocess.Popen(
                    command,
                    cwd=cwd,
                    start_new_session=sys.platform != "win32",
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                    if sys.platform == "win32"
                    else 0,
                )
            )
        print(
            f"Frontend: http://127.0.0.1:{web_port} | API: http://127.0.0.1:{api_port}/docs",
            flush=True,
        )
        print("Press Ctrl+C to stop both applications.", flush=True)
        while not shutdown_requested:
            for process in processes:
                return_code = process.poll()
                if return_code is not None:
                    print(
                        f"Development server exited ({return_code}); stopping both.",
                        file=sys.stderr,
                    )
                    return return_code or 1
            time.sleep(0.2)
        return 0
    finally:
        for process in reversed(processes):
            stop_process(process)
        for item, handler in previous_handlers.items():
            signal.signal(item, handler)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["setup", "dev", "test", "lint", "build"])
    task = parser.parse_args().task
    try:
        if task == "setup":
            run([executable("uv"), "sync", "--locked"], BACKEND)
            run([executable("npm"), "ci"], FRONTEND)
        elif task == "dev":
            return dev()
        elif task == "test":
            run(python_command("pytest"), BACKEND)
            run([executable("npm"), "test"], FRONTEND)
        elif task == "lint":
            run(
                python_command(
                    "ruff",
                    "check",
                    "--config",
                    "pyproject.toml",
                    "app",
                    "tests",
                    "benchmarks",
                    "migrations",
                    "../tools",
                ),
                BACKEND,
            )
            run(
                python_command(
                    "ruff",
                    "format",
                    "--check",
                    "--config",
                    "pyproject.toml",
                    "app",
                    "tests",
                    "benchmarks",
                    "migrations",
                    "../tools",
                ),
                BACKEND,
            )
            run(
                python_command("mypy", "app", "tests", "benchmarks", "migrations", "../tools"),
                BACKEND,
            )
            run([executable("npm"), "run", "typecheck"], FRONTEND)
            run([executable("npm"), "run", "lint"], FRONTEND)
        else:
            run([executable("npm"), "run", "build"], FRONTEND)
    except subprocess.CalledProcessError as error:
        return error.returncode or 1
    except OSError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
