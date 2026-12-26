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

## Observed 26 December result

[Hosted run 51903130748](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51903130748)
executed merge revision `486ebfb610d07565d3676d23a7aec17c5eddfd74` from implementation
`7ae2c5e617d8b1dcc839f86e965cddba474f9ec5`. All nine observer tests and the live metadata
check passed. The current root index is
`sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76`;
the pinned root remains
`sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`.
Both select Linux/amd64 manifest
`sha256:c0f2c86bffc717a7b42cb53ff6022ff5f51f25f355ef496fca4b06b316e78fcd`
and config
`sha256:723f5e668f1236dad0dddf33cafd94cf6761ae91d42885cc04213133fb41d6d9`.

[Retained observation and scan/vendor/APT bindings](../../evidence/runtime-vendor-recheck-20261226.json)
keep this no-change result separate from the still-failing OS policy. The normalized
[SQLite scanner inputs](../../evidence/debian-oci-vendor-20261226/sqlite-inputs.json)
and [vendor slice](../../evidence/debian-oci-vendor-20261226/sqlite-vendor-slice.json)
replay offline with `scripts.debian_vendor_triage replay`: 233 matches, 132 groups,
82 blocking matches across ten sources. Compared with the retained December 22
snapshot, 19 UNKNOWN rows were added and nine no longer reported; missing rows
are not claimed fixed. No private NAWA image or cloud runtime was tested.
