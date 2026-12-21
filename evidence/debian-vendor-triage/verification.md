# Executed Debian vendor-status review

Reviewed on 21 December 2026 using local Python 3.12.10 on Windows and a network-disabled dpkg query against the previously bound Linux image. Parent repository revision: `1adaeb9214d3c055b48c678cc8545195b645b2d2`.

The official vendor snapshot was retrieved at 2026-12-21T12:17:09.161765+00:00. Its HTTP Last-Modified value was Mon, 21 Dec 2026 11:19:15 GMT. The receipt binds 102947061 bytes with SHA-256 `4f3b646d7c54b7c82eb523ddfa2f3fab75766a910a56136412480056c66ba14c`. This is local acquisition evidence, not a signed vendor attestation.

**Result: all 112 source/advisory records remain vendor-open for trixie.** They cover all 211 scanner package/advisory matches. The 71 blocking matches correspond to 35 source/advisory records across nine source packages. There is no scanner severity downgrade, gate change, exception or production acceptance.

## Blocking source-package matrix

| Debian source package | Distinct advisory records | High package matches | Unknown package matches |
|---|---:|---:|---:|
| util-linux | 4 | 36 | 0 |
| sqlite3 | 16 | 6 | 10 |
| libseccomp | 7 | 0 | 7 |
| ncurses | 1 | 4 | 0 |
| xz-utils | 3 | 0 | 3 |
| systemd | 1 | 2 | 0 |
| acl | 1 | 1 | 0 |
| dpkg | 1 | 1 | 0 |
| perl | 1 | 1 | 0 |

Each row needs vendor-status tracking and source-version review when a fix appears. No accountable human owner or due date was supplied; both remain pending. An open record with a no-DSA annotation is not converted into an accepted risk.

## Blocking vendor records

| Source package | Advisory | Scanner severities | Vendor trixie state |
|---|---|---|---|
| acl | [CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369) | HIGH | open |
| dpkg | [CVE-2026-91094](https://security-tracker.debian.org/tracker/CVE-2026-91094) | HIGH | open |
| libseccomp | [TEMP-0000000-402D17](https://security-tracker.debian.org/tracker/TEMP-0000000-402D17) | UNKNOWN | open |
| libseccomp | [TEMP-0000000-414660](https://security-tracker.debian.org/tracker/TEMP-0000000-414660) | UNKNOWN | open |
| libseccomp | [TEMP-0000000-43231F](https://security-tracker.debian.org/tracker/TEMP-0000000-43231F) | UNKNOWN | open |
| libseccomp | [TEMP-0000000-AE2C66](https://security-tracker.debian.org/tracker/TEMP-0000000-AE2C66) | UNKNOWN | open |
| libseccomp | [TEMP-0000000-ED49F3](https://security-tracker.debian.org/tracker/TEMP-0000000-ED49F3) | UNKNOWN | open |
| libseccomp | [TEMP-0000000-F88C7E](https://security-tracker.debian.org/tracker/TEMP-0000000-F88C7E) | UNKNOWN | open |
| libseccomp | [TEMP-0000000-FCA4C0](https://security-tracker.debian.org/tracker/TEMP-0000000-FCA4C0) | UNKNOWN | open |
| ncurses | [CVE-2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720) | HIGH | open |
| perl | [CVE-2026-9538](https://security-tracker.debian.org/tracker/CVE-2026-9538) | HIGH | open |
| sqlite3 | [CVE-2026-119373](https://security-tracker.debian.org/tracker/CVE-2026-119373) | HIGH | open |
| sqlite3 | [CVE-2026-119374](https://security-tracker.debian.org/tracker/CVE-2026-119374) | HIGH | open |
| sqlite3 | [CVE-2026-119379](https://security-tracker.debian.org/tracker/CVE-2026-119379) | HIGH | open |
| sqlite3 | [CVE-2026-119586](https://security-tracker.debian.org/tracker/CVE-2026-119586) | HIGH | open |
| sqlite3 | [CVE-2026-152923](https://security-tracker.debian.org/tracker/CVE-2026-152923) | UNKNOWN | open |
| sqlite3 | [CVE-2026-154739](https://security-tracker.debian.org/tracker/CVE-2026-154739) | HIGH | open |
| sqlite3 | [CVE-2026-154740](https://security-tracker.debian.org/tracker/CVE-2026-154740) | HIGH | open |
| sqlite3 | [CVE-2026-156327](https://security-tracker.debian.org/tracker/CVE-2026-156327) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156328](https://security-tracker.debian.org/tracker/CVE-2026-156328) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156329](https://security-tracker.debian.org/tracker/CVE-2026-156329) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156330](https://security-tracker.debian.org/tracker/CVE-2026-156330) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156331](https://security-tracker.debian.org/tracker/CVE-2026-156331) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156332](https://security-tracker.debian.org/tracker/CVE-2026-156332) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156333](https://security-tracker.debian.org/tracker/CVE-2026-156333) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156334](https://security-tracker.debian.org/tracker/CVE-2026-156334) | UNKNOWN | open |
| sqlite3 | [CVE-2026-156335](https://security-tracker.debian.org/tracker/CVE-2026-156335) | UNKNOWN | open |
| systemd | [CVE-2026-16742](https://security-tracker.debian.org/tracker/CVE-2026-16742) | HIGH | open |
| util-linux | [CVE-2026-76642](https://security-tracker.debian.org/tracker/CVE-2026-76642) | HIGH | open |
| util-linux | [CVE-2026-78408](https://security-tracker.debian.org/tracker/CVE-2026-78408) | HIGH | open |
| util-linux | [CVE-2026-78409](https://security-tracker.debian.org/tracker/CVE-2026-78409) | HIGH | open |
| util-linux | [CVE-2026-78410](https://security-tracker.debian.org/tracker/CVE-2026-78410) | HIGH | open |
| xz-utils | [TEMP-0000000-071C74](https://security-tracker.debian.org/tracker/TEMP-0000000-071C74) | UNKNOWN | open |
| xz-utils | [TEMP-0000000-6EAC3E](https://security-tracker.debian.org/tracker/TEMP-0000000-6EAC3E) | UNKNOWN | open |
| xz-utils | [TEMP-0000000-BA0480](https://security-tracker.debian.org/tracker/TEMP-0000000-BA0480) | UNKNOWN | open |

## Validation and scope

Thirteen new generated triage tests passed on Windows and again in a Linux container with Docker networking disabled. The network-disabled replay reproduced the saved comparison exactly apart from replay time; [execution record](offline-replay-verification.json). Cases cover binary/source epoch separation, ambiguous inventory, grouping without dropping matches, no-DSA handling, resolved-but-unreviewed status, missing/unknown vendor data, mismatched input, duplicates, release mismatch and typed presence markers.

The collector tied raw scan bytes to the previous summary, tied the queried local image index to the artifact record, and matched all installed binary versions before assigning source package names/versions. The offline replay reproduced the same 211 matches, 112 groups and 71 blockers. Tracker descriptions, contact fields and raw image history are excluded from saved inputs.

Application source, runtime requirements, Dockerfile, image contents and scanner policy were not changed. The selected-source content ID remains the prior value. The previous 392-test runtime result is historical; it was not re-run for this metadata tooling change.

Known limits: the tracker JSON schema can change; the saved slice is historical; vendor resolved status would still require source-version review; installed packages are not an exploitability assessment. Hosted CI and accountable risk acceptance remain pending. The OS gate remains blocked by 51 high and 20 unknown matches.

Records: [normalized scan/source inputs](scan-source-inputs.json), [vendor slice and receipt](vendor-slice.json), [triage summary](triage-summary.json), [rule tests](rule-tests.json). Full grouped JSON can be regenerated by the offline replay; it is kept in scratch rather than duplicated here.

[Reproduction and interpretation](../../docs/100-Debian-Vendor-Status-Triage.md).
