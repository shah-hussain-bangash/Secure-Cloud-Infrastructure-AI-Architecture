# Executed local container verification

Executed on 21 December 2026 using Windows Docker Desktop, Linux containers, Docker Engine 29.8.2 and Python 3.12.15 inside the image.

Parent application revision: `b142fcccdbe1e6bf762a099d48a243b5cd33d4f8`. Packaging changes are identified by the hashes in [raw results](container-verification.json) and the containing Git commit. No cloud resources or existing databases were used.

## Failure reproduced

An image built from the previous Dockerfile could not import securecloud.app: `ModuleNotFoundError: No module named scripts`. Runtime scripts and architecture records were absent. The former Dockerfile had no non-root user or exercised container evidence.

## Observed results

| Check | Actual result |
|---|---|
| Exact image content | 189 selected files; no unexpected files under /app |
| User | UID/GID 10001 |
| Network-disabled in-image suite | 392 passed; zero failures/errors/skips |
| Existing local quality criteria | 6/6 passed |
| Readiness/liveness | HTTP readiness successful; Docker healthcheck healthy |
| Generated case | Created through loopback HTTP, retained after container restart |
| Restart to observed readiness | 1.453 seconds in this single local replay |
| Filesystem/runtime restrictions | Read-only root and application source, bounded tmpfs, dropped capabilities, no-new-privileges, 512 MiB/1 CPU/128 PIDs |
| Provider state | Model and cloud disconnected |

Image ID: `sha256:6f95831acdc994446ee45745fe1df8b90f0a7b3a9dbdc9f972f4fbc7e8995031`.

Included-byte selected-source ID: `b59f0c7156b5f111d35580ae95d1a12bb7d16905377617bf86b1c4dff1a0c0c1`. This differs from prior raw-source evidence because this Windows Git checkout converts text newlines. No earlier source-bound R01/R04 approval is reused; the 392-test result is freshly executed in this exact image.

## Scope and diagnostic limits

The default fixture HTTP replay is unauthenticated. Existing bearer allow/deny behavior is exercised by the Python suite; SSO, managed identities and identity lifecycle were not tested.

The first allowlist attempt admitted directory descendants; the exact-image assertion failed. Directory exceptions were removed before the passing build. A new internal network could not be allocated because the host address pools were exhausted. The smoke used the existing bridge with loopback publication; outbound network access was not blocked during HTTP smoke. The Python quality run separately used --network none.

A restart changed Docker's ephemeral published port. The initial runner timed out using the former port; the final runner resolves the new loopback port after restarting. Its persistence assertions then passed.

Only uniquely named disposable test containers and volumes were removed. No unrelated networks, volumes or processes were changed. Images remain for review. The compose configuration passed docker compose config --quiet; the verifier exercised equivalent runtime controls directly through Docker, not docker compose up.

This is one container restart, not image rollback, operational backup retention, disaster recovery, RTO/RPO acceptance or a representative workload benchmark. The base is digest pinned, but a transitive package lock, vulnerability review, hosted pipeline execution and cloud deployment remain pending.

The new main-targeted workflow has not executed successfully. Existing hosted Actions failures remain unresolved; no billing settings or repository visibility were changed.

Reproduction, prioritized backlog and five-minute demonstration: [container guide](../docs/97-Container-Packaging-and-Implementation-Backlog.md).
