"""Regression tests for the interactive diagnostic approval boundary."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from bnsh import cli, command_runner


class DiagnosticCLITests(unittest.TestCase):
    def invoke(self, decision: str, interactive: bool = True):
        with tempfile.TemporaryDirectory() as cwd:
            stdin = io.StringIO()
            stdout = io.StringIO()
            argv = ["bnsh", "diagnostic", "python-version", "--cwd", cwd]
            with (
                patch.object(sys, "argv", argv),
                patch.object(sys, "stdin", stdin),
                patch.object(stdin, "isatty", return_value=interactive),
                patch("builtins.input", return_value=decision),
                patch.object(command_runner, "run_diagnostic", wraps=command_runner.run_diagnostic) as run,
                redirect_stdout(stdout),
            ):
                with self.assertRaises(SystemExit) as caught:
                    cli.main()
                return caught.exception.code, stdout.getvalue(), run.call_count

    def test_reject_does_not_execute(self):
        code, _, calls = self.invoke("REJECT")
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, 0)

    def test_noninteractive_input_does_not_execute(self):
        code, _, calls = self.invoke("APPROVE", interactive=False)
        self.assertNotEqual(code, 0)
        self.assertEqual(calls, 0)

    def test_approved_python_returns_json(self):
        code, output, calls = self.invoke("APPROVE")
        self.assertEqual(code, 0)
        self.assertEqual(calls, 1)
        result = json.loads(output[output.index("\n{", 1) + 1:])
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("Python", result["stdout"])
        self.assertFalse(result["timed_out"])


    def test_runner_denies_unapproved_and_unsupported_commands(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as cwd, patch("subprocess.run") as run:
            with self.assertRaises(PermissionError):
                command_runner.run_diagnostic("python-version", cwd=Path(cwd))
            with self.assertRaises(ValueError):
                command_runner.run_diagnostic(
                    "unsupported; echo injected", cwd=Path(cwd), approved=True
                )
            run.assert_not_called()

    def test_cli_denies_changed_command_after_preview(self):
        preview = (sys.executable, "-I", "--version")
        changed = ("synthetic-different-executable", "--version")
        with (
            patch.object(command_runner, "diagnostic_argv", side_effect=[preview, changed]),
            patch("subprocess.run") as execute,
        ):
            code, _, calls = self.invoke("APPROVE")
            self.assertNotEqual(code, 0)
            self.assertEqual(calls, 1)
            execute.assert_not_called()

    def test_runner_denies_changed_working_directory_before_execution(self):
        from pathlib import Path

        with (
            tempfile.TemporaryDirectory() as reviewed,
            tempfile.TemporaryDirectory() as actual,
            patch("subprocess.run") as execute,
        ):
            with self.assertRaises(PermissionError):
                command_runner.run_diagnostic(
                    "python-version", cwd=Path(actual), approved=True,
                    expected_argv=command_runner.diagnostic_argv("python-version"),
                    expected_cwd=Path(reviewed).resolve(),
                )
            execute.assert_not_called()

    @unittest.skipUnless(sys.platform == "win32", "Windows PowerShell verification")
    def test_approved_powershell_executes_on_windows(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as cwd:
            result = command_runner.run_diagnostic(
                "powershell-version", cwd=Path(cwd), approved=True
            )
        self.assertEqual(result["exit_code"], 0, result["stderr"])
        self.assertFalse(result["timed_out"])
        self.assertRegex(result["stdout"].strip(), r"^\d+\.\d+")
