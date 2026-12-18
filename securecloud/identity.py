"""Non-enforcing identity-policy rehearsal with generated principals only.

No real identity, session, external access, credential, or permission changes.
The returned decisions are examples; never use them to authorize a request.
"""
from dataclasses import dataclass
from types import MappingProxyType

POLICY_VERSION = "demo-iam-v1"
TENANT = "CAMPUS-DEMO-A"
ACTIONS = (
    "read_evidence", "create_case", "create_draft",
    "review_case", "review_draft", "read_audit", "export_aggregate",
    "maintain_role_catalog",
)
ROLE_PERMISSIONS = MappingProxyType({
    "administrator": frozenset({"maintain_role_catalog"}),
    "analyst": frozenset({"read_evidence", "create_case", "create_draft"}),
    "reviewer": frozenset({"read_evidence", "review_case", "review_draft"}),
    "auditor": frozenset({"read_audit", "export_aggregate"}),
})
REVIEW_ACTIONS = frozenset({"review_case", "review_draft"})


@dataclass(frozen=True)
class Principal:
    identifier: str
    role: str
    tenant: str
    active: bool = True


PRINCIPALS = MappingProxyType({
    p.identifier: p for p in (
        Principal("DEMO-ADMIN", "administrator", TENANT),
        Principal("DEMO-ANALYST", "analyst", TENANT),
        Principal("DEMO-REVIEWER", "reviewer", TENANT),
        Principal("DEMO-AUDITOR", "auditor", TENANT),
        Principal("DEMO-INACTIVE", "analyst", TENANT, False),
        Principal("DEMO-OTHER-TENANT", "analyst", "CAMPUS-DEMO-B"),
    )
})


def rehearse(actor_id: str, action: str, resource_tenant: str,
             author_id: str | None = None) -> dict:
    """Evaluate hypothetical metadata, not a real access request."""
    actor = PRINCIPALS.get(actor_id)
    if actor is None:
        reason = "unknown_principal"
    elif not actor.active:
        reason = "inactive_principal"
    elif resource_tenant != TENANT or actor.tenant != resource_tenant:
        reason = "scope_mismatch"
    elif action not in ACTIONS:
        reason = "unknown_action"
    elif action not in ROLE_PERMISSIONS.get(actor.role, frozenset()):
        reason = "role_not_permitted"
    elif action in REVIEW_ACTIONS:
        author = PRINCIPALS.get(author_id)
        if author is None or author.tenant != resource_tenant:
            reason = "unverified_author"
        elif author.identifier == actor.identifier:
            reason = "separation_of_duties"
        elif author.role != "analyst":
            reason = "invalid_author_role"
        else:
            reason = "policy_match"
    else:
        reason = "policy_match"
    return {
        "actor": actor_id,
        "role": actor.role if actor else "unknown",
        "action": action,
        "resource_tenant": resource_tenant,
        "author": author_id,
        "decision": "allow_example" if reason == "policy_match" else "deny_example",
        "reason": reason,
        "policy_version": POLICY_VERSION,
        "enforcement": False,
    }


# Fixed fictional scenarios only; no public arbitrary-principal evaluation endpoint.
SCENARIOS = (
    ("Analyst reads evidence", "DEMO-ANALYST", "read_evidence", TENANT, None, "policy_match"),
    ("Analyst creates case", "DEMO-ANALYST", "create_case", TENANT, None, "policy_match"),
    ("Analyst creates draft", "DEMO-ANALYST", "create_draft", TENANT, None, "policy_match"),
    ("Analyst cannot review", "DEMO-ANALYST", "review_case", TENANT, "DEMO-ANALYST", "role_not_permitted"),
    ("Reviewer can review case", "DEMO-REVIEWER", "review_case", TENANT, "DEMO-ANALYST", "policy_match"),
    ("Reviewer can review draft", "DEMO-REVIEWER", "review_draft", TENANT, "DEMO-ANALYST", "policy_match"),
    ("Reviewer cannot review own draft", "DEMO-REVIEWER", "review_draft", TENANT, "DEMO-REVIEWER", "separation_of_duties"),
    ("Review requires known author", "DEMO-REVIEWER", "review_case", TENANT, None, "unverified_author"),
    ("Review requires analyst author", "DEMO-REVIEWER", "review_case", TENANT, "DEMO-ADMIN", "invalid_author_role"),
    ("Auditor can read audit", "DEMO-AUDITOR", "read_audit", TENANT, None, "policy_match"),
    ("Auditor can export aggregates", "DEMO-AUDITOR", "export_aggregate", TENANT, None, "policy_match"),
    ("Auditor cannot change a case", "DEMO-AUDITOR", "create_case", TENANT, None, "role_not_permitted"),
    ("Admin can maintain role catalog", "DEMO-ADMIN", "maintain_role_catalog", TENANT, None, "policy_match"),
    ("Admin cannot review evidence draft", "DEMO-ADMIN", "review_draft", TENANT, "DEMO-ANALYST", "role_not_permitted"),
    ("Unknown principal denied", "DEMO-MISSING", "read_evidence", TENANT, None, "unknown_principal"),
    ("Inactive principal denied", "DEMO-INACTIVE", "read_evidence", TENANT, None, "inactive_principal"),
    ("Out-of-scope principal denied", "DEMO-OTHER-TENANT", "read_evidence", TENANT, None, "scope_mismatch"),
    ("Unknown operation denied", "DEMO-ANALYST", "unregistered_action", TENANT, None, "unknown_action"),
)


def identity_report() -> dict:
    decisions = []
    for title, actor, action, tenant, author, expected_reason in SCENARIOS:
        result = rehearse(actor, action, tenant, author)
        expected = "allow_example" if expected_reason == "policy_match" else "deny_example"
        decisions.append({
            "scenario": title, **result, "expected": expected,
            "expected_reason": expected_reason,
            "passed": result["decision"] == expected and result["reason"] == expected_reason,
        })
    return {
        "classification": "synthetic",
        "policy_version": POLICY_VERSION,
        "enforcement": False,
        "scope": "Generated policy decisions only; no authentication, endpoint authorization, real audit log or role assignment.",
        "roles": [{"role": role, "permissions": sorted(permissions)}
                  for role, permissions in ROLE_PERMISSIONS.items()],
        "summary": {"total": len(decisions), "passed": sum(d["passed"] for d in decisions),
                    "allow": sum(d["decision"] == "allow_example" for d in decisions),
                    "deny": sum(d["decision"] == "deny_example" for d in decisions)},
        "decisions": decisions,
    }
