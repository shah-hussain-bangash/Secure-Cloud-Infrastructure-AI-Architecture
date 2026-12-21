# Executed image assurance and remaining release blockers

Tested source: `0acd9b03f5d4bb91cc909ba92829e0db700e0e26`. Local Windows Docker Desktop with Linux amd64 containers, Docker Engine 29.8.2 and Buildx v0.37.2. The updated image uses Python 3.12.16.

The base update removes 92 package/advisory pairs with 0 added pairs in this database snapshot. This is a scanner-reported package comparison, not exploit validation.

| Measurement | Previous pinned base | Refreshed pinned base |
|---|---:|---:|
| Debian version | 13.7 | 13.8 |
| OS packages | 87 | 87 |
| Package/advisory matches | 303 | 211 |
| Critical matches | 0 | 0 |
| High matches | 65 | 51 |
| Medium matches | 127 | 72 |
| Low matches | 91 | 68 |
| Unknown matches | 20 | 20 |
| Matches with a listed fixed version | 92 | 0 |

**OS policy remains blocked.** The refreshed image still has 51 high and 20 unknown-severity matches. No fixed version is listed for any remaining match in this snapshot. No exceptions or risk acceptance were added. End-of-life status was not explicitly reported and remains unverified.

## Independently scoped local checks

- 392/392 existing application tests and all six quality criteria passed inside the refreshed image with network disabled. The 20 installed runtime distributions matched the hash lock.
- Thirteen generated assurance-rule tests passed, including wrong/dirty revision, different base/subject/image, stale data, empty inventory and modified blob rejection. These are separate from the 392 application tests.
- Readiness/liveness, read-only application source and generated-case restart persistence passed. Observed restart-to-readiness was 1.515 seconds in this one local replay.
- All 15 referenced OCI blobs and nine layer blobs passed digest/size checks. The attestation names the expected source revision, repository and refreshed base.
- The imported runtime index digest matches Buildx output; the OS scan config digest matches the verified image config. See the local binding record.
- The final OS scan ran with Docker network none against the verified layout using a freshly downloaded database. The initial baseline diagnostic used offline-scan flags without disabling its container network; that distinction is retained in its summary.

## What these results do not establish

The provenance is unsigned, builder identity is unauthenticated and BuildKit reports incomplete resolved dependencies. No trusted release provenance, SLSA level, hermetic build or independent source/identity attestation is claimed.

The actual scanner operation completed successfully. The policy wrapper then returned a blocking result because findings remain. This is expected policy enforcement, not a clean security result. No hosted CI success, deployment, paid service or production approval follows.

The first Trivy attempt could not read the OCI tar directly. The checker now materializes only verified members into a fresh OCI directory; Trivy scans that directory. Archives, caches and raw history remain in ignored scratch. No Docker socket or image upload was used.

Remaining work: triage the 51 high and 20 unknown matches with upstream/vendor information, reassess when fixes appear, and evaluate a narrower runtime only if justified. Source-built Python/native components, optional drivers, tooling, license and malware assessment remain separate. Accountable risk/release owners and hosted acceptance remain pending.

Records: [final OS summary](os-image-summary.json), [final findings](os-image-findings.json), [baseline summary](baseline/os-image-summary.json), [baseline findings](baseline/os-image-findings.json), [provenance summary](image-provenance-summary.json), [unsigned statement](image-provenance-statement.json), [runtime replay](container-results.json), [rule tests](rule-tests.json), [artifact binding](local-binding-record.json).

[Reproduction and policy](../../docs/99-Local-Image-Scan-and-Unsigned-Provenance.md).
