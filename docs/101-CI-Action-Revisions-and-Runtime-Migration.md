# CI action revisions and Node 24 configuration migration

This milestone follows PR #7 at `29018a34799f767133bc074cd08bf40e910262a6`.
It updates three workflow files and records their upstream action revisions.
It does not establish hosted workflow execution or remove the existing OS blockers.

## Observed actions and selected revisions

The old action declarations used moving major tags and their metadata declared
node20. The current official stable releases observed on 21 December 2026 declare
node24. Their release tags were resolved through the official repository APIs to
commit objects, and action.yml was read at each exact commit.

| Action | Prior moving ref | Selected release | Pinned commit |
|---|---|---|---|
| actions/checkout | v4 | v7.0.1 | 3d3c42e5aac5ba805825da76410c181273ba90b1 |
| actions/setup-python | v5 | v7.1.0 | 6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 |
| actions/setup-node | v4 | v7.2.0 | 8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce |
| actions/upload-artifact | v4 | v7.0.2 | cf430e030ddbb5b0abf93d22962f4752f3646cd9 |

[Pin manifest and upstream links](../.github/action-pins.json).
Nine action references across the three workflows use these full commit IDs,
with release comments for review. Pinning prevents later tag movement from
silently changing these references; it does not establish that the selected
upstream code is safe or independently audited.

GitHub's Node 20 removal notice recommends Node 24 action releases. The selected
setup/checkout documentation requires a compatible runner, with v2.327.1 as the
documented Node 24 minimum. Hosted runner compatibility remains to be observed.
No insecure-runtime override is configured.

The action's internal JavaScript runtime is separate from the workload runtime.
The project still requests Python 3.12 and Node 22 for its existing checks.

## Configuration decisions

- All workflows explicitly grant only contents: read. There are no write grants
  or deployment/OIDC permissions in this configuration.
- Every checkout sets persist-credentials: false; the older phase3 workflow was
  missing this setting. Its job also now has a ten-minute timeout.
- setup-node explicitly disables automatic package-manager caching. These checks
  do not need a package-manager cache, so the newer default is not adopted silently.
- upload-artifact explicitly retains archive: true, the existing names/path
  contracts, the fourteen-day retention and the missing-file warning behavior.
  It does not switch to raw single-file upload mode.
- The used inputs were compared with the exact upstream action metadata. Broader
  behavior of these major-version migrations still needs a hosted run.

No token, repository/organization setting, branch protection, billing condition
or deployment environment was changed.

## Actual local validation

The first actionlint execution found a pre-existing YAML error in the container
workflow's inline pip download command. The --only-binary=:all: argument ended
with a colon followed by a space, which YAML treated as mapping syntax.
That run command now uses a block scalar. No lint rule was disabled.

A digest-pinned actionlint 1.7.12 container then checked all three workflows with
Docker networking disabled and a read-only repository mount. It completed with
no diagnostics and exit code zero. This is YAML/expression/shell static analysis,
not execution of checkout, setup or artifact upload on a GitHub runner.

[Executed evidence and workflow hashes](../evidence/ci-action-pins-verification.json).

The quality workflow now runs the same pinned linter. The application source,
runtime wheel lock, image and existing OS policy are unchanged. Existing runtime
tests and vulnerability results remain historical; no new 392-test application
execution is claimed for this workflow-only change.

## Update and rollback procedure

1. Read the official action release notes and action.yml for a candidate release.
2. Resolve its tag to a commit in the exact expected actions/* repository;
   dereference annotated tags if present. Record the full commit and metadata.
3. Compare every input used by these workflows, cache/artifact behavior, credentials
   and minimum runner requirements. Review the code/change scope separately where needed.
4. Change the full commit references and the manifest together. Run actionlint
   without suppressing diagnostics and review permissions in all jobs.
5. Observe actual hosted setup, test, artifact and policy behavior before treating
   the migration as accepted. Preserve the earlier evidence and unresolved failures.

To reproduce the local lint:

```bash
docker run --rm --network none \
  --mount type=bind,source="$PWD",target=/repo,readonly --workdir /repo \
  rhysd/actionlint@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667 -oneline
```

Rollback is a reviewed revert of these workflow/configuration changes; it does
not roll back an application deployment. The pin manifest is a review record,
not an automatic update service or an all-purpose workflow security policy.

Hosted CI remains unverified, including major-version action compatibility.
The prior account-level runner blocker is unresolved. The separate OS policy
still blocks 51 high and 20 unknown package/advisory matches.

References:
[GitHub secure-use guidance](https://docs.github.com/en/actions/reference/security/secure-use),
[Node 20 removal](https://github.blog/changelog/2026-09-23-node-20-is-no-longer-available-in-github-actions/),
[actionlint](https://github.com/rhysd/actionlint).
