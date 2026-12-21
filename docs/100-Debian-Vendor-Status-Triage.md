# Debian vendor-status triage for the remaining OS findings

This milestone follows PR #6 at `1adaeb9214d3c055b48c678cc8545195b645b2d2`.
It reviews the existing Debian 13.8 image's findings against a separately
retrieved Debian Security Tracker snapshot for **trixie**.

**No findings are cleared and no risk exceptions are granted.** The local OS gate
still blocks 51 high and 20 unknown-severity package/advisory matches.

## Observed outcome

All 211 remaining scanner matches join to 112 distinct source-package/advisory
records. The tracker snapshot lists every one of those 112 records as open for
trixie. The 71 blocking scanner matches group into 35 source/advisory records
across nine source packages. Grouping does not reduce the scanner match count.

[Executed review, source-package matrix and blocking advisory links](../evidence/debian-vendor-triage/verification.md).

## Source identity and evidence

The collector verifies the raw scan checksum against the published scan summary
and checks that the local Docker image index matches the recorded artifact binding.
It queries dpkg with Docker networking disabled, then verifies the image tag still
resolves to the same index. Every scanned binary version must match that inventory.

Source names and versions come from dpkg's source:Package and source:Version fields.
They are not inferred by copying a binary epoch or dropping a binary-only version
suffix. For example, a binary package with an epoch can belong to a differently
versioned source package. The collector preserves both values exactly.

The full vendor JSON is downloaded only from the official HTTPS tracker endpoint,
with default certificate verification and a 128 MiB bound. Acquisition records the
URL, retrieval time, HTTP metadata and SHA-256. Raw tracker data and raw scan history
stay in ignored scratch. The saved vendor slice includes only the source/advisory
release fields used in this review, and is bound to the normalized scan inputs.

The acquisition receipt is local evidence, not a signed Debian snapshot or a
trusted timestamp. Replaying the saved slice reproduces this historical review;
it does not refresh vendor information or re-scan an image.

## Conservative status handling

| Vendor data | Recorded interpretation |
|---|---|
| open | Vendor lists the issue as open |
| undetermined | Vendor determination remains incomplete |
| resolved | Review installed source version and vendor fix information before acting |
| Missing issue/release | Vendor comparison remains unassessed |
| Unsupported status/schema | Remains unassessed; no optimistic fallback |
| no-DSA annotation or ignored reason | Recorded separately; does not clear an open issue |
| Repository version | Preserved as archive metadata; never treated as a fixed version |

Scanner severity and vendor urgency remain separate fields. No automatic severity
downgrade follows from vendor urgency, a no-DSA annotation or a point-update flag.
This tool does not compare Debian versions, determine exploitability, assign a
human risk owner, accept risk or alter scanner thresholds.

The release policy remains the existing OS scan gate. A successful metadata replay
only means the input/slice comparison ran successfully; it is not release approval.

## Reproduction

Fetch a new snapshot into a new scratch directory:

```bash
python -m scripts.fetch_debian_tracker --new-directory <scratch>/vendor-snapshot
```

For a fresh collection, use the raw scan produced by the image scanner, its
published summary/binding and the same locally imported image:

```bash
python -m scripts.debian_vendor_triage collect \
  --raw-scan <scratch>/scan/os-scan.json \
  --scan-summary evidence/image-assurance/os-image-summary.json \
  --binding evidence/image-assurance/local-binding-record.json \
  --vendor-json <scratch>/vendor-snapshot/tracker.json \
  --receipt <scratch>/vendor-snapshot/receipt.json \
  --image securecloud-assurance-final:20261221 \
  --output-directory <scratch>/triage
```

To reproduce the saved historical comparison without a network or Docker query:

```bash
python -m scripts.debian_vendor_triage replay \
  --inputs evidence/debian-vendor-triage/scan-source-inputs.json \
  --snapshot evidence/debian-vendor-triage/vendor-slice.json \
  --output-directory <scratch>/replay
python -m scripts.test_debian_vendor_triage --output <scratch>/rule-tests.json
```

Missing mappings, different image/scan bytes, incomplete slices, duplicate records,
wrong releases and changed input hashes fail validation. Fresh acquisition rejects
a stale/future retrieval receipt. Offline replay retains the original retrieval
time even when executed later. The CI step is explicitly a frozen-snapshot replay,
with rule tests; it is not a fresh vendor assessment. Hosted execution is unverified.

## Next decisions

The source-package matrix makes the remaining review manageable without hiding
duplicate package exposure. Review the linked vendor records when new fixes or
status changes appear; compare any fix with the recorded installed source version
using established Debian tooling. Rebuild and re-scan before claiming remediation.

A narrower runtime is a separate architecture decision requiring a concrete package
dependency review and full application validation. No essential package removal,
risk acceptance, production deployment or additional cloud integration was performed.
Accountable risk/release owners remain unassigned rather than invented.

References:
[Debian tracker](https://security-tracker.debian.org/tracker/),
[Tracker guidance](https://security-team.debian.org/security_tracker.html),
[Debian trixie release](https://www.debian.org/releases/trixie/).
