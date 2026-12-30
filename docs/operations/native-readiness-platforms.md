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
