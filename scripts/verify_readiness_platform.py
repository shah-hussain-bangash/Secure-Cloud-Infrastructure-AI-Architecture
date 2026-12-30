"""Record native readiness-observer verification without retaining private fixtures."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULES = ('tests.test_readiness_alert', 'scripts.test_readiness_observer', 'scripts.test_readiness_checkpoint')
EXPECTED_TESTS = 30


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = {}

    def startTest(self, test):
        super().startTest(test); self.outcomes[test.id()] = 'passed'

    def addFailure(self, test, error):
        self.outcomes[test.id()] = 'failed'; super().addFailure(test, error)

    def addError(self, test, error):
        self.outcomes[test.id()] = 'error'; super().addError(test, error)

    def addSkip(self, test, reason):
        self.outcomes[test.id()] = 'skipped'; super().addSkip(test, reason)

    def addExpectedFailure(self, test, error):
        self.outcomes[test.id()] = 'expected_failure'; super().addExpectedFailure(test, error)

    def addUnexpectedSuccess(self, test):
        self.outcomes[test.id()] = 'unexpected_success'; super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, error):
        if error is not None: self.outcomes[test.id()] = 'failed_subtest'
        super().addSubTest(test, subtest, error)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-system', choices=('Linux', 'Windows'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Use a new output path')
    revision = git('rev-parse', 'HEAD')
    clean_before = not git('status', '--porcelain')
    system = platform.system()
    report = {'classification': 'native_readiness_platform_verification',
        'recorded_utc': datetime.now(timezone.utc).isoformat(), 'tested_revision': revision,
        'expected_system': args.expected_system, 'system': system, 'os_name': os.name,
        'release': platform.release(), 'os_version': platform.version(),
        'machine': platform.machine(), 'python': platform.python_version(),
        'python_minor_matches': sys.version_info[:2] == (3, 12),
        'logical_cpus_reported': os.cpu_count(), 'memory_allocation_measured': False,
        'runner_image_os': os.environ.get('ImageOS'), 'runner_image_version': os.environ.get('ImageVersion'),
        'lock_backend': 'msvcrt' if os.name == 'nt' else 'fcntl' if os.name == 'posix' else 'unsupported',
        'source_clean_before': clean_before, 'modules': list(MODULES), 'expected_tests': EXPECTED_TESTS,
        'tests': [], 'tests_run': 0, 'passed': False, 'user_workstation_tested': False,
        'production_approved': False, 'cloud_accepted': False,
        'raw_checkpoints_journals_credentials_retained': False,
        'unverified': ['Windows ACL and reparse-point/link isolation', 'native Windows Docker/PostgreSQL acceptance',
                       'host/power-loss or distributed-storage recovery', 'external alert delivery'],
        'platform_branches_not_exercised': ['POSIX permission bits/symlink cases', 'POSIX O_NOFOLLOW', 'POSIX directory fsync']
            if system == 'Windows' else ['Windows byte-range locking and native Windows filesystem behavior'],
        'scope': 'Same 30 state/owned-loopback/CLI/checkpoint tests on the observed native OS. No app-dependency install, cloud query, Docker use, existing service control or deployment.'}
    if system == args.expected_system and clean_before and report['python_minor_matches']:
        suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
        result = unittest.TextTestRunner(verbosity=2, resultclass=RecordedResult).run(suite)
        report.update(tests_run=result.testsRun,
            tests=[{'id': name, 'outcome': outcome} for name, outcome in sorted(result.outcomes.items())],
            failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
            expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses))
        report['passed'] = (result.wasSuccessful() and result.testsRun == EXPECTED_TESTS
            and len(result.outcomes) == EXPECTED_TESTS and all(v == 'passed' for v in result.outcomes.values()))
    report['source_clean_after'] = not git('status', '--porcelain')
    report['passed'] = report['passed'] and report['source_clean_after']
    args.output.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as target: json.dump(report, target, indent=2)
    print(json.dumps({key: report[key] for key in ('tested_revision', 'system', 'python', 'lock_backend', 'tests_run', 'passed')}))
    return 0 if report['passed'] else 1


if __name__ == '__main__': raise SystemExit(main())
