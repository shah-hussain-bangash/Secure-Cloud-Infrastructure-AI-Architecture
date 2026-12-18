# Phase 5 — Advisory assistant and governance foundation

Status: Implemented as a synthetic local reference. The assistant is a deterministic template, not an LLM or trained model.

## Workflow
1. Create a fictional case using an existing generated evidence event.
2. Request a draft. The local provider summarizes only the known synthetic event and matching asset; it does not use the free-text case note.
3. Display source reference, provider version, uncertainty and review topics.
4. Create a new draft revision if needed. An older pending revision is superseded.
5. Record an illustrative decision and rationale for the latest pending revision. Previous decisions remain in local history.
6. Inspect the contract regression table. No draft can modify infrastructure or approve a real action.

## Boundaries
No external API, model keys, real data, monitoring, autonomous actions or operational recommendations. No actual authentication or independent reviewer identity. Draft decisions are distinct from case decisions. A demo acceptance is not authorization, risk acceptance or compliance evidence.

## New local interfaces
- Draft list and decision history
- Create a deterministic draft from a synthetic case
- Record a demo decision tied to its current revision
- Read the deterministic regression results

## Evaluation
The ten scenario fixtures include three valid source records and seven insufficient-evidence examples. These assess the contract and reference behavior, not statistical model quality. Future model selection requires separately approved scope, representative evaluation, data review and release acceptance.

## Startup
Stop the local server, pull the update and restart the same virtual environment. No new dependencies. Existing SQLite case tables are preserved; draft tables are added automatically. Use only fictional data and loopback access.

See [verification evidence](../evidence/phase5-local-verification.md).
