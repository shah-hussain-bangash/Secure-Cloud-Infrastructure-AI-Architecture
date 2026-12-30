# Native readiness observer verification

The observer/checkpoint code has a platform-dependent lock boundary: `fcntl` on POSIX and `msvcrt` byte-range locks on Windows. Linux success does not qualify Windows behavior. The new hosted matrix runs the same 30 state, owned-loopback HTTP, CLI and checkpoint tests natively on Ubuntu and Windows with Python 3.12.

No application packages are installed: this bounded suite uses the standard library. There is no Docker, cloud API, existing workstation, credential store, self-hosted runner or shared-service operation. The workflow has contents-read permission and removes checkout credentials. Test servers/processes and private files are generated in owned temporary paths and cleaned up.

## Acceptance

The runner records actual OS/release, Python, lock backend, tested revision, runner image metadata and each fixed test identifier/outcome. Acceptance requires the expected OS, clean source before/after, exactly 30 tests/outcomes and all passing, with no skips or expected failures. A wrong OS, import error, omitted case, failure or unexpected source mutation cannot produce a passing receipt. Private generated file contents, tokens, journals, absolute temporary paths and exception details are excluded from the artifact.

The cases include cooperating-writer exclusion, lock release after killing an owned writer, replacement failure preserving the previous checkpoint, exact target/policy rejection, recent-response replay, and separate real CLI processes opening then recovering an incident. A pre-restart healthy sample cannot satisfy the new recovery streak. No tests restart or alter an existing service.

## Reproduce

From a clean checkout on the native OS:

```powershell
py -3.12 -m scripts.verify_readiness_platform --expected-system Windows --output .local\native-windows-001.json
```

```bash
python -m scripts.verify_readiness_platform --expected-system Linux --output .local/native-linux-001.json
```

Use a new output path. The report records the observed Python patch rather than promising the moving hosted-runner/Python-minor selection is immutable. Preserve the tested revision/report; later platform updates need their own evidence.

## Boundaries and remaining work

Windows does not execute the POSIX permission-bit/symlink cases, `O_NOFOLLOW` or parent-directory fsync branch. Those omissions are listed even if the 30 test methods all pass. Windows ACL isolation, user-workstation behavior, native Windows Docker/PostgreSQL, host/power-loss, remote filesystems and external incident delivery remain unverified. A hosted Windows result is not a test on the user's Windows PC. No full Windows application/container acceptance is inferred.

The local runtime image/recovery evidence remains separate, as do the failing OS release gates. Azure target/owner, source-bound provider plan, explicit deployment authorization and approved telemetry/incident destination are still required for the reference cloud journey.

## Recorded hosted result

Reviewed source `f54fb70e085e316c96e57c53c294fa73c3400495`, executed merge `ab3704d9d69e31a538179c895b8b9f94ddfac683`, passed [native run 52728100405](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52728100405) on both platforms:

| Observed platform | Python | Lock path | Tests/outcomes | Reported logical CPUs |
| --- | --- | --- | --- | ---: |
| Windows Server 2025, build 10.0.26100, AMD64 | 3.12.10 | msvcrt | 30/30 passed; zero skips | 4 |
| Linux 7.0.0-1024-azure, x86_64 | 3.12.16 | fcntl | 30/30 passed; zero skips | 4 |

Both reported clean source before/after and matched the expected OS/Python minor. The Windows run actually exercised native byte-range writer exclusion, lock release after a killed owned process, replacement-failure preservation and separate CLI restart/recovery. No implementation change was needed to make those checks pass; the gap was missing native execution evidence.

The [sanitized combined receipt](../../evidence/native-readiness-platforms-20261230.json) retains each fixed case outcome, software/runner metadata, tested revision, job/artifact IDs and verified archive digests. Logical CPU counts are runner-reported allocations; memory, filesystem type and capacity were not measured. Native Windows ACL/reparse-point isolation and user-workstation acceptance remain pending, despite zero skipped test methods. POSIX-only assertions omitted on Windows are explicitly listed in its report.

The existing application and image workflows also passed at this source; the separate OS release gate remains red. No deployment, cloud target ownership or external incident delivery was accepted. Later receipt/documentation-only commits leave the native runner, workflow and tested code unchanged.
