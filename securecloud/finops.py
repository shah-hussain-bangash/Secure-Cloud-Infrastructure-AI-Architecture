"""Fictional cloud cost allocation and review planning; no metering or resource changes."""
from collections import Counter
import json
from pathlib import Path


def finops_report(fixture, cloud):
    if set(fixture) != {"classification","dataset","currency","as_of","provider_envelopes","resource_review_examples","illustrative_low_utilization_pct"} or fixture["classification"] != "synthetic" or fixture["dataset"] != "campus-finops-planning-v1" or fixture["currency"] != "AED" or cloud["classification"] != "synthetic" or cloud["currency"] != "AED":
        raise ValueError("Expected fictional AED planning sources.")
    providers = ("Azure","AWS","GCP")
    envelope = {}
    for row in fixture["provider_envelopes"]:
        if set(row) != {"provider","monthly_example_budget_aed"} or row["provider"] not in providers or row["provider"] in envelope:
            raise ValueError("Invalid provider budget reference.")
        amount = row["monthly_example_budget_aed"]
        if type(amount) is not int or amount <= 0:
            raise ValueError("Positive integer example budget required.")
        envelope[row["provider"]] = amount
    if set(envelope) != set(providers):
        raise ValueError("All fictional providers require a budget example.")
    threshold = fixture["illustrative_low_utilization_pct"]
    if type(threshold) is not int or threshold != 20:
        raise ValueError("Expected fixed illustrative review threshold.")
    resources = {r["id"]:r for r in cloud["resources"]}
    rows = []
    seen = set()
    for row in fixture["resource_review_examples"]:
        if set(row) != {"resource_id","example_utilization_pct"} or row["resource_id"] not in resources or row["resource_id"] in seen:
            raise ValueError("Invalid or duplicate fictional resource reference.")
        seen.add(row["resource_id"])
        value = row["example_utilization_pct"]
        if value is not None and (type(value) is not int or not 0 <= value <= 100):
            raise ValueError("Expected invented integer utilization percent or unknown.")
        r = resources[row["resource_id"]]
        status = "unknown" if value is None else "review_example" if value < threshold else "no_threshold_flag"
        rows.append({**row,"provider":r["provider"],"owner":r["owner"],"kind":r["kind"],"monthly_example_aed":r["monthly_aed"],
                     "review_status":status})
    if seen != resources.keys():
        raise ValueError("All fictional resource examples required.")
    costs = []
    owners = Counter()
    for r in rows:
        owners[r["owner"]] += r["monthly_example_aed"]
    for provider in providers:
        total = sum(r["monthly_example_aed"] for r in rows if r["provider"] == provider)
        difference = envelope[provider] - total
        costs.append({"provider":provider,"monthly_example_aed":total,"monthly_example_budget_aed":envelope[provider],
                      "difference_aed":difference,"status":"above_example_budget" if difference<0 else "within_example_budget"})
    totals = sum(r["monthly_example_aed"] for r in rows)
    budgets = sum(envelope.values())
    counts = Counter(r["review_status"] for r in rows)
    return {"classification":"synthetic","dataset":fixture["dataset"],"currency":"AED","as_of":fixture["as_of"],
            "scope":"Arbitrary planning costs and invented utilization percentages only. No actual bills, measured utilization, savings estimates, purchase, resource optimization or budget authorization.",
            "production_approved":False,"illustrative_threshold_pct":threshold,
            "summary":{"resources":len(rows),"monthly_example_aed":totals,"monthly_example_budget_aed":budgets,"difference_aed":budgets-totals,
            "above_example_budget_count":sum(r["status"]=="above_example_budget" for r in costs),
            "review_counts":{k:counts[k] for k in ("review_example","no_threshold_flag","unknown")}},
            "providers":costs,"owners":[{"owner":k,"monthly_example_aed":v} for k,v in sorted(owners.items())],"resources":rows}


def load_finops_report(root: Path, cloud):
    return finops_report(json.loads((root/"fixtures"/"finops-demo.json").read_text(encoding="utf-8")),cloud)
