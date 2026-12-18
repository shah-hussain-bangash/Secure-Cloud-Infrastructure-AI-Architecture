# Recruiter and architecture interview case study

**Project:** Secure Cloud Infrastructure & AI Architecture (SecureCloud AI)  
**Author:** Shah Hussain Bangash  
**Scope:** Independently reproducible local architecture reference using synthetic records.

## 60-second introduction

I developed a reference workspace connecting infrastructure evidence, governance and human-reviewed advisory workflows across cloud, EUC and facilities domains. I chose an evidence-oriented architecture instead of a centralized administrative control plane: each service owner retains responsibility while the local workspace makes ownership, provenance and review status visible.

The project includes an enterprise architecture package, 27 traceable requirements, eight documented architecture decisions, a working dashboard and a reproducible local quality gate. The latest Linux and Windows runs each passed 86 automated tests, 16 integrated checks and 58 generated scenarios. These results establish the prototype's contracts, not production security or customer impact. Hosted CI is currently blocked by a GitHub-reported billing/spending-limit condition.

## Six-minute live walkthrough

| Time | Demonstrate | Explain |
|---|---|---|
| 0:00–0:45 | Overview and infrastructure domains | Business problem, source ownership, synthetic boundary |
| 0:45–1:30 | Cloud planning and connector lab | Generated normalization contracts across Azure, AWS and GCP; no accounts attached |
| 1:30–2:45 | Evidence, fictional case and advisory draft | Evidence linkage, revision-bound draft review, separate case review |
| 2:45–3:30 | AI and identity policy labs | Fixed scenarios, abstention and non-enforcing policy rehearsal |
| 3:30–4:30 | Architecture governance register | 27 requirements; proposed owners; 9 local, 7 rehearsal, 11 proposed; production gate not approved |
| 4:30–6:00 | Reports, quality gate and handover | Actual verification, recovery, limitations, hosted CI blocker and review plan |

[Actual screenshots](../evidence/screenshots/README.md) · [Architecture register screenshot](../evidence/screenshots/09-architecture-governance.png)

## Architecture discussion prompts

**Why use a modular application rather than distributed services?** The demonstration workload does not justify distribution complexity. The local modular reference keeps contracts explicit and reproducible; production placement requires real workload evidence.

**What does the physical-security domain actually cover?** Generated service-level facilities freshness metadata. It neither integrates nor controls cameras, doors or building systems, and it excludes individual access history and video.

**What is the AI component?** A deterministic structured mock provider with an evidence-match/abstention contract and versioned illustrative human review. It is not a trained model or an autonomous agent.

**How are identities handled?** The reference shows policy scenarios and separation of duties conceptually; it has no actual authentication or enforced endpoint authorization.

**How did you evaluate recovery?** Disposable SQLite backup, restore, integrity and equality of 12 read-API payloads. That result does not establish production recovery guarantees or PostgreSQL runtime compatibility.

**How do you handle a release blocker?** Preserve independent local evidence, record the actual CI platform message, do not mislabel a failed hosted run, and leave production acceptance unapproved until review criteria are met.

## Portfolio / CV bullet candidates

- Designed and implemented a synthetic enterprise architecture reference spanning cloud, EUC, facilities metadata, cybersecurity governance and human-reviewed advisory workflows.
- Produced an architecture review package with four conceptual/implementation views, 27 traceable requirements, eight decisions and six proposed delivery acceptance gates.
- Built a FastAPI/SQLite dashboard and reproducible quality gate; verified 86 automated tests, 16 integrated checks and 58 fixed contract scenarios on both Linux and Windows.
- Demonstrated sampled browser workflows, aggregate reporting, disposable recovery and truthful release governance; published nine actual screenshots and raw verification records.

Use these as portfolio project achievements, not claims of enterprise client deployment or actual business savings.

## Job fit discussion

| Target role | Artifact to emphasize |
|---|---|
| Infrastructure / Cloud Solution Architect | Domain context, normalized metadata, technology decision matrix and delivery gates |
| Cybersecurity / Physical Security / EUC Solution Architect | Evidence ownership, domain boundaries, governance requirements and privacy scope |
| Enterprise AI Solution Architect | Advisory-only architecture, mock-provider contracts, evidence traceability and human review |
| Lead / Principal AI Engineer | Modular delivery, repeatable quality evidence, decision trade-offs and limitations |

The portfolio supports architecture interviews but does not replace role-specific production experience or certifications. No percentage job-match score is assigned without a current job description and evidence-based comparison.

[Final architecture handover](43-Phase-20-Enterprise-Portfolio-Handover.md) · [Verified quality evidence](../evidence/phase19-local-verification.md).
