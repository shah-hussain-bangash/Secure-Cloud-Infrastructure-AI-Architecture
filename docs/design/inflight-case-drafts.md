# Preserve a newer case draft during submission

A browser regression reproduced a real loss of work: while a generated case
request was held, the analyst changed the note. When the original request
succeeded, the old completion handler cleared the newer note. The first hosted
regression failed with an expected non-empty draft and an actual empty value.

The handler now captures the event and raw note at submission. On success it
clears the note only if both are still exactly unchanged. A changed note or
selected event is kept, including through the follow-up report refresh. The
recorded case still contains the original captured request; newer text is not
silently submitted. Feedback names the submitted event and says when edits were
retained. The create action remains disabled while its request is pending; the
form fields stay editable.

A read-only “Last submitted draft” panel keeps the actual submitted event and
trimmed note distinct from the editable form. Its state is submitting, recorded
or unconfirmed. Recorded is not an approval. If an uncertain response arrives
after edits, the page explains that the current draft is a different request.
The analyst can inspect and manually restore the original values before retrying;
the existing exact-payload idempotency key is retained for that unchanged retry.

The snapshot is rendered with text content in the existing page, never browser
storage, telemetry or an external provider. It clears on reload, as does the
existing in-memory retry key; submitted cases remain in the local workspace.
Only the latest submitted snapshot is shown. Server-side authorization,
validation, payloads and idempotency semantics are unchanged.

## Reproduce

Run the existing [isolated Chrome verifier](../../scripts/verify_dashboard_design.py)
with an installed browser and a new output directory. It holds real local case
requests, edits either the note or event during the wait, releases the original
request, and checks both persisted data and the retained current form across six
widths. At 390px it also replaces a successful response with a controlled 502,
keeps the newer draft visible, reconstructs the original request from the
read-only snapshot and checks that the retry persists no duplicate case.

The test-only reproduction at `64f56f2411ed042cbd163e8ce9461fae0474be91`
failed in [run 52501350807](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52501350807)
at merge `59b27ff86ee39daeeafa2aabdfd26d7904f0e9a2`: the newer note was empty after
API success. Corrected implementation `1b513786044211b1ec7f7df9774a673a9c285a61`
passed all 392 existing tests locally and **473 browser checks** in
[run 52502091489](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52502091489)
at merge `1988ede5eec185f59c699cbc6df7b4f75900db8d`.

[Bound results](../../evidence/inflight-case-draft-20261229.json) retain the failed
reproduction, 14 new regression outcomes, six viewport measurements and browser
identity. [Desktop](../../evidence/inflight-case-draft-20261229/desktop.png) and
[mobile](../../evidence/inflight-case-draft-20261229/mobile.png) captures were
visually reviewed. The newer note/event survived, original values were persisted
in exactly one case per tested submission, and an explicitly reconstructed
uncertain request retried without duplication. All writes use a
disposable generated database and owned loopback server; no real user workspace,
cloud resource, model provider or production identity is contacted.
