# Enterprise service management and IT operations architecture

## Objective

Show how a solution architect can establish service ownership, visibility of service-level planning, review evidence and change decision accountability. This is a fixed fictional reporting model, not a working help desk, live monitoring, incident response system or operational release workflow.

## Service catalog

Reuse the four service definitions and owners from the continuity rehearsal rather than inventing a second independent catalog:

- Evidence data workspace
- Architecture workspace
- End-user computing support
- Facilities evidence review

Each has an illustrative acknowledgement target in minutes and a fictional business-hours support label. These are not approved service-level agreements, real coverage or availability guarantees. Acknowledgement timing is distinct from service restoration, uptime and resolution.

## Fictional review records

Six invented service request, review and incident-record examples compare supplied elapsed minutes with their example target. Three fall within the example target, two are above and one has no elapsed input (unknown). Equality counts within; unknown is not counted as either within or above. No incident investigation, response, ticket creation, routing or production action is performed. Actual ITSM would require authorized owners, an agreed clock, customer-facing SLAs, telemetry, identity and representative evidence.

## Change and release governance

Three proposed change-review packages link the existing architecture gates G3, G4 and G5 without altering their statuses. All packages remain unapproved. A documented gate reference does not authorize work. The actual release decision remains not approved.

## Architecture

```mermaid
flowchart LR
    A[Fictional service review fixture] --> D[Local read-only report]
    B[Continuity service and owner catalog] --> D
    C[Architecture gate catalog] --> D
    D --> E[Service management dashboard]
```

The local API `GET /api/itsm` returns the fixed report. The panel shows service catalog, illustrative acknowledgement comparisons, and change governance evidence. It also links to the continuity and architecture registers. Failed refresh clears report data and shows unavailable status.

[Local verification](../evidence/itsm-dashboard-verification.md).
