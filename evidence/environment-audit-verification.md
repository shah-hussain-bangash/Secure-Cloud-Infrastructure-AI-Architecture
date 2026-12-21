# Environment audit verification — 19 December 2026

The local suite passed 257/257 tests with zero failures, errors or skips; all six synthetic quality criteria passed. See `environment-audit-quality-results.json` for actual dependency versions and integrated results.

Strict reference mode exited 1 with zero tests executed because Python and three direct dependencies differ from the reference. This expected refusal is recorded in `environment-audit-strict-results.json`. Five new regression tests cover matching requirements (including extras), Python/package mismatches, missing distributions, unsupported or empty requirements and rejection before test discovery.

The updated selected-source package contains 151 files plus three generated documents. Every manifest record verified, and all 257 tests passed after extraction into a fresh temporary directory using the existing Python/dependencies. See `environment-audit-package-extraction.json`. This replay does not establish a matching reference environment or independent review.

No network installation, payment, billing adjustment, provider connection, main-branch update or merge was performed. Hosted CI remains separately blocked; no hosted success is claimed. The audit checks direct installed distributions only, not their transitive dependency graph or optional extras.
