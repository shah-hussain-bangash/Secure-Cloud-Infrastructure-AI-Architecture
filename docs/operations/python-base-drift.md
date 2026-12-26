# Official Python base review

The runtime profiles deliberately pin Python 3.12-slim by digest. Builds do not
follow a mutable tag automatically. The [manifest observer](../../scripts/inspect_python_base.py)
checks whether the official tag currently resolves to different declared Linux
amd64 image content, separately from the existing OS scan and signed APT review.

The observer permits only `docker.io/library/python`. It resolves the tag's root
digest, reads subsequent metadata by digest and verifies each returned manifest's
content hash and descriptor size. It selects exactly one declared linux/amd64
manifest. Missing/ambiguous platforms, external descriptor URLs, mismatched bytes,
duplicate JSON keys and unsupported schemas block observation. One display newline
is tolerated only when removing it exactly restores the expected content digest.

An index can change because of another architecture or an attestation. That does
not by itself mean this runtime changed: comparison uses the selected platform
manifest. The image config digest is recorded, but config/layer content is not
downloaded or executed. Platform claims come from registry descriptors; runtime
compatibility, package changes, patch effectiveness and signatures are unverified.

The existing Docker/Buildx client handles registry access. Each metadata process
uses the already tested owned-process output/deadline helper, a 60s deadline and
a 2 MiB response bound plus one display-newline allowance. It has an empty,
temporary Docker configuration rather than inheriting registry credentials.
The observer invokes no build, image pull/run/push, service control or cloud API.

```bash
python -m unittest scripts.test_python_base -v
python -m scripts.inspect_python_base --output .local/python-base/new-observation.json
```

Use Linux/POSIX for the live process adapter and a new output path. The independent
`Official Python base drift` CI job publishes public digest metadata only. A
failure there does not stop the separate scan/vendor/APT jobs from executing.
Finding a candidate does not change Dockerfiles or the release gate.

For a different platform manifest, first review the official source and retained
package changes, then build a separately pinned candidate, exercise its actual
application and recovery paths, and rescan it. Preserve the baseline and unresolved
findings. No tag observation is a remediation or deployment approval.

Reference: [Docker imagetools inspect](https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/).
