"""Local diagnostic command definitions; no command execution."""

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
