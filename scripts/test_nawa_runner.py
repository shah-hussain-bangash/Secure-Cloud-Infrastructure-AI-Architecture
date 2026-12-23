"""Regress the observed Docker timeout, low-space and caller-owned scratch failures."""
from collections import namedtuple
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from scripts.nawa_runner import inspect_runner, MIN_FREE_BYTES, DOCKER_TIMEOUT_SECONDS


class RunnerTests(unittest.TestCase):
    def space(self, free):
        return lambda _: namedtuple("Usage", "free")(free)

    def good(self, arguments, **kwargs):
        self.assertEqual(kwargs["timeout"], DOCKER_TIMEOUT_SECONDS)
        value = "linux" if "info" in arguments else ("5.6.0" if "compose" in arguments else "29.8.2")
        return subprocess.CompletedProcess(arguments, 0, value, "")

    def test_available_runner_and_scratch_probe_cleanup(self):
        with TemporaryDirectory() as directory:
            result = inspect_runner(directory, execute=self.good, disk_usage=self.space(MIN_FREE_BYTES))
            self.assertTrue(result["passed"])
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_low_space_stops_before_docker(self):
        def forbidden(*args, **kwargs):
            self.fail("Docker must not run when host scratch is already below its guard")
        with TemporaryDirectory() as directory:
            result = inspect_runner(directory, execute=forbidden, disk_usage=self.space(MIN_FREE_BYTES - 1))
            self.assertFalse(result["passed"])
            self.assertEqual(result["blockers"], ["scratch_below_three_gib"])

    def test_timeout_stops_without_further_daemon_calls_or_raw_diagnostics(self):
        calls = []
        def timeout(arguments, **kwargs):
            calls.append(arguments)
            raise subprocess.TimeoutExpired(arguments, DOCKER_TIMEOUT_SECONDS, output="private diagnostic")
        with TemporaryDirectory() as directory:
            result = inspect_runner(directory, execute=timeout, disk_usage=self.space(MIN_FREE_BYTES))
            self.assertEqual(len(calls), 1)
            self.assertEqual(result["blockers"], ["docker_version_timeout"])
            self.assertNotIn("private diagnostic", str(result))

    def test_windows_engine_or_invalid_tool_metadata_is_blocked(self):
        for field in ("linux_engine", "docker_version", "compose_version"):
            def execute(arguments, **kwargs):
                result = self.good(arguments, **kwargs)
                name = "linux_engine" if "info" in arguments else ("compose_version" if "compose" in arguments else "docker_version")
                if field == name:
                    result.stdout = "windows" if field == "linux_engine" else "untrusted diagnostic"
                return result
            with self.subTest(field=field), TemporaryDirectory() as directory:
                result = inspect_runner(directory, execute=execute, disk_usage=self.space(MIN_FREE_BYTES))
                self.assertFalse(result["passed"])
                self.assertEqual(result["blockers"], [field + "_unsupported_or_failed"])
                self.assertNotIn("untrusted diagnostic", str(result))

    def test_missing_cli_and_unavailable_scratch_have_explicit_blockers(self):
        with TemporaryDirectory() as directory:
            def missing(*args, **kwargs):
                raise FileNotFoundError("sensitive machine path")
            result = inspect_runner(directory, execute=missing, disk_usage=self.space(MIN_FREE_BYTES))
            self.assertEqual(result["blockers"], ["docker_version_unavailable"])
            file = Path(directory) / "file"
            file.write_text("fixture")
            result = inspect_runner(file, execute=self.good)
            self.assertEqual(result["blockers"], ["scratch_unavailable"])


if __name__ == "__main__":
    unittest.main()
