# Development Environment Plan

**SecureCloud AI | Phase 2 document 22 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## Proposed stack
| Layer | Candidate | Verification before selection |
|---|---|---|
| Frontend | Next.js / React / TypeScript | Version compatibility and build review |
| Backend | Python / FastAPI / Pydantic | Contract and domain tests |
| Database | PostgreSQL | Schema, migrations, restore |
| Identity | Local test identity / OIDC candidate | Authorized scope scenarios |
| Model | Deterministic fixture first | Evaluation baseline |
| Local environment | Docker Compose candidate | Reproducible setup |
| Testing | pytest, frontend unit/browser suite | Repeatable results |
| CI | GitHub Actions candidate | Build and test evidence |

## Proposed folder responsibilities
`apps/web` presentation; `services/api` application domains; `packages/contracts` versioned contracts; `fixtures` synthetic datasets; `tests` unit, integration and evaluation; `infra` reviewed local/staging design; `evidence` sanitized results; `docs` reviewed decisions.

## Startup sequence (plan, not executed)
Review architecture and scope; inventory tool versions; choose pinned dependencies; prepare local configuration without secrets in source; create generated seed records; verify clean builds; implement a connected inventory slice; confirm test reports. No paid cloud resource or external connection will be created by this plan.

## Configuration governance
Document required settings and safe defaults. Actual credentials remain outside version control. Separate local and approved staging configuration, clearly label dataset classification, and review authorized integration scope before any real connection. Changes to existing enterprise security controls are out of scope.

## Readiness checklist
Reproducible startup, synthetic fixture validation, version-controlled migrations, build checks, documented environment, manual case workflow, test evidence and known limitations. Record tool versions and actual command outcomes when implementation begins; do not claim readiness before execution.
