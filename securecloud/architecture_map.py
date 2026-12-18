"""Conceptual portfolio domain grouping, never an infrastructure discovery map."""
from .architecture_governance import architecture_report

# Groupings describe architecture responsibilities, not technical connectivity.
GROUPS = (
    ("Service domains", (
        ("Cloud", "Multi-cloud planning"),
        ("Physical security", "Facilities evidence"),
        ("EUC", "End-user computing"),
    )),
    ("Governance and assurance", (
        ("Cyber governance", "Cybersecurity governance"),
        ("Identity", "Identity and access"),
        ("AI", "AI governance"),
        ("Data", "Data and evidence"),
        ("Governance", "Enterprise GRC"),
    )),
    ("Delivery and operations", (
        ("Enterprise", "Enterprise architecture"),
        ("Operations", "Continuity and recovery"),
        ("UX", "End-user experience"),
    )),
)


def conceptual_map(catalog):
    report = architecture_report(catalog)
    by_domain = {row["domain"]: row for row in report["domains"]}
    expected = {domain for _, members in GROUPS for domain, _ in members}
    if set(by_domain) != expected:
        raise ValueError("The conceptual map must cover every catalog domain exactly.")
    groups = []
    for label, members in GROUPS:
        nodes = []
        for domain, title in members:
            subset = [r for r in report["requirements"] if r["domain"] == domain]
            nodes.append({
                "domain": domain, "title": title,
                "counts": {key: by_domain[domain][key] for key in ("total", "local_verified", "rehearsal_only", "proposed")},
                "requirements": [{"id":r["id"], "description":r["requirement"], "owner":r["owner"], "status":r["status"], "evidence_or_gate":r["evidence_or_gate"]} for r in subset],
            })
        groups.append({"title": label, "domains": nodes})
    return {
        "classification": "synthetic",
        "scope": "Conceptual portfolio responsibilities only. No actual topology, route, connection, deployment, control enforcement or production approval.",
        "production_approved": False,
        "summary": {"groups":len(groups), "domains":len(expected), **report["summary"]},
        "groups": groups,
    }
