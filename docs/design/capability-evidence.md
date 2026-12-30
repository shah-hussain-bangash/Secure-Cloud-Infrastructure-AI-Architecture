# Capability evidence and remaining work

The historical roadmap describes earlier milestones. The Implementation section now adds a dated, author-maintained register of ten scoped capabilities: implemented local checks, simulations, a blocked release gate and pending acceptance. It links the reviewed revision and recorded run result beside each limitation and next step.

## Contract

`fixtures/capability-evidence.json` is validated atomically by `securecloud/capability_evidence.py` and returned alongside current runtime information by the existing `/api/implementation-status` endpoint. Its existing access policy still applies. A malformed, missing or oversized record yields no partial capability claims; runtime environment reporting remains available.

Only this repository's immutable source links, numbered CI runs and issues are accepted. An implemented row requires recorded passing CI evidence; a blocked row requires a recorded failed gate. These structural checks do not independently attest remote results. Reviewers must inspect the linked run, tested revision and scope. The register has a content fingerprint and date, not an automatic freshness or release decision.

The UI uses text nodes, native search/status controls, explicit empty/error/loading states and a horizontally contained evidence table. Refresh clears old claims while loading. A read generation guard prevents an older failure from erasing a newer response. Search and filtering are local. Quick Access focuses the panel heading.

No provider calls, tests or live GitHub requests occur when this panel loads. No deployment button or approval path is added. Production, cloud and independent acceptance remain pending. Update the source register through review when new evidence changes a capability; retain the exact tested revision and meaningful limitations.

## Prioritized acceptance backlog

| Priority | Remaining outcome | Acceptance criterion |
| --- | --- | --- |
| 1 | Review OS release findings | Inspect recorded image findings and base-image drift; a supported rebuilt image must pass the existing gate without suppressing findings. |
| 2 | Establish Azure target and owner | An authorized owner supplies target scope, read-only inventory and a provider-generated plan capture accepted by the existing intake tools. No scope match grants deployment approval. |
| 3 | Complete one reference journey | Reviewed plan plus explicit deployment authorization, authenticated request, observable processing, controlled failure and verified recovery on the target. |
| 4 | Complete external acceptance | Disposable IdP lifecycle checks, independently reviewed experience and authorized provider/model evaluation, each with revision-bound results. |

## Verification

Eight focused unit tests cover malformed evidence, immutable link boundaries, unsupported status/approval promotion, matching recorded results and separation from runtime facts. The dashboard browser harness adds six checks at each of six viewport widths for records, local filtering, contained overflow, failed reads, retry and overlapping reads. These are executable checks; a passing result must be recorded separately after execution.

The register intentionally cites the preceding reviewed revision (`dadb84c3a372e716aca06b92f1ae2d9c0ea403b1`). It never claims that its own presence verifies the current running server. No cloud deployment or acceptance was performed by this change.
