"""Approved fixed local diagnostics with no arbitrary shell execution."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def diagnostic_argv(name: str) -> tuple[str, ...]:
    """Resolve only known, read-only diagnostics into fixed argument vectors."""
    if name == "python-version":
        return (sys.executable, "-I", "--version")
    if name == "powershell-version":
        if os.name == "nt":
            paths = (
                Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PowerShell/7/pwsh.exe",
                Path(os.environ.get("SystemRoot", r"C:\Windows"))
                / "System32/WindowsPowerShell/v1.0/powershell.exe",
            )
        else:
            paths = (
                Path("/usr/bin/pwsh"), Path("/usr/local/bin/pwsh"),
                Path("/opt/homebrew/bin/pwsh"),
            )
        executable = next((path for path in paths if path.is_absolute() and path.is_file()), None)
        if executable is None:
            raise FileNotFoundError("PowerShell not found in a supported installation directory")
        return (
            str(executable.resolve()), "-NoLogo", "-NoProfile", "-NonInteractive",
            "-Command", "$PSVersionTable.PSVersion.ToString()",
        )
    raise ValueError("Unsupported diagnostic")


def run_diagnostic(
    name: str, *, cwd: Path, approved: bool = False,
    expected_argv: tuple[str, ...] | None = None,
    expected_cwd: Path | None = None,
) -> dict[str, str | int | bool | None]:
    """Run a fixed diagnostic only after the local operator authorizes it.

    A caller that previews a command must pass the reviewed argv and directory;
    compare them with the actual resolved invocation immediately before execution.
    """
    import subprocess

    if approved is not True:
        raise PermissionError("Diagnostic execution requires approval")
    argv = diagnostic_argv(name)
    directory = cwd.resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Working directory must be a directory")
    if expected_argv is not None and argv != expected_argv:
        raise PermissionError("Command changed; approval is no longer valid")
    if expected_cwd is not None and directory != expected_cwd:
        raise PermissionError("Working directory changed; approval is no longer valid")
    env = {
        key: os.environ[key] for key in (
            "SystemRoot", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE",
            "LANG", "LC_ALL", "LC_CTYPE",
        ) if key in os.environ
    }
    env["POWERSHELL_TELEMETRY_OPTOUT"] = "1"

    def limited(value: bytes | None) -> str:
        return (value or b"")[:4096].decode("utf-8", errors="replace")

    try:
        result = subprocess.run(
            argv, cwd=directory, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, shell=False, check=False, timeout=10,
        )
        return {"stdout": limited(result.stdout), "stderr": limited(result.stderr),
                "exit_code": result.returncode, "timed_out": False}
    except subprocess.TimeoutExpired as exc:
        return {"stdout": limited(exc.stdout), "stderr": limited(exc.stderr),
                "exit_code": None, "timed_out": True}
    except OSError:
        return {"stdout": "", "stderr": "Unable to start diagnostic",
                "exit_code": None, "timed_out": False}
