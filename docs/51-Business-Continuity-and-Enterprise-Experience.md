# Business continuity and enterprise experience

## Purpose and scope

A local fictional business continuity and disaster recovery architecture rehearsal adds planning visibility for four service groups. It is not a continuity plan for a real organization and does not execute restores or contact infrastructure.

- Business impact categories and proposed service owners.
- Direct service dependencies with duplicate, unknown and circular relationships rejected.
- Illustrative recovery time objective (RTO) and recovery point objective (RPO), in minutes.
- Fictional tabletop elapsed/loss inputs, labels for stated backup plan evidence and direct dependency review suggestions.
- Explicit missing-example outcomes; no implied readiness, actual recovery measurement, certification or operational approval.

Fixed fixture: [continuity-demo.json](../fixtures/continuity-demo.json). A read-only `GET /api/continuity` report is built at application startup. Example outcomes: one meets both invented targets, two have a gap, one has no exercise input. Direct dependency suggestions flag a dependency that did not meet both invented targets; they are not a transitive dependency analysis or an outage prediction. Actual BIA, recovery plans, backup integrity, restoration procedures, owner acceptance and independent verification would be separate controlled activities.

## Visual experience

- Refreshed typography, hero photography, navy/teal palette and spacing.
- Original generated data-center and operations-center photographs, optimized as local WebP assets.
- Responsive dedicated demo sign-in at `/signin.html`, plus a dashboard link.
- Visible demo-only credentials, password visibility toggle and local form feedback.
- The existing dashboard remains directly accessible. This visual sign-in does not authenticate, restrict routes, create sessions or transmit/store credentials. Do not enter a real password or expose the unauthenticated portal publicly.

### Demo access

Username: `demo.architect`  
Password: `SecureCloud-Demo-2026`

Open http://127.0.0.1:8918/signin.html after starting the local server. Click **Use demo credentials** or type the fictional values, then **Enter demo workspace**. Choose **Continuity planning** in the navigation.

## Verification

See [local verification](../evidence/continuity-enterprise-experience-verification.md). Browser rendering and production authentication are not verified by the mock interaction tests.
