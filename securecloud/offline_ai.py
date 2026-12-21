"""Bounded transient comparison of imported structured replies against generated evidence."""
from decimal import Decimal
from itertools import combinations
import hashlib
import json
import math
from statistics import median
from .governed_ai import governed_summary, POLICY, EvidencePacket

MAX_BYTES=131072
SLOTS=("A","B","C","D")


class EvaluationError(ValueError):
    pass


class StaleBenchmark(EvaluationError):
    pass


def benchmark(fixture):
    assets={a["asset_id"]:a for a in fixture["assets"]}
    cases=[]
    for i,event in enumerate(fixture["events"],1):
        cases.append({"scenario_id":f"SC-AI-{i:02}","event":event,"asset":assets[event["asset_id"]],"expected":"advisory_draft"})
    first=fixture["events"][0]
    for label,event in (("missing_source",None),("external_source",{**first,"classification":"external"}),("unknown_category",{**first,"category":"unknown"})):
        cases.append({"scenario_id":f"SC-AI-{len(cases)+1:02}","event":event,"asset":assets[first["asset_id"]],"expected":"abstain","condition":label})
    basis={"format_version":1,"policy":POLICY,"cases":cases}
    identifier=hashlib.sha256(json.dumps(basis,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return identifier,cases


def benchmark_report(fixture):
    identifier,cases=benchmark(fixture)
    return {"format_version":1,"benchmark_id":identifier,"classification":"generated_contract_benchmark","policy":POLICY,
            "scenarios":[{"scenario_id":c["scenario_id"],"event":c["event"],"asset":c["asset"],"expected_policy_decision":c["expected"],"condition":c.get("condition","admitted_generated_source")} for c in cases],
            "limits":{"max_bytes":MAX_BYTES,"max_candidates":4,"max_records_per_candidate":len(cases)},
            "scope":"Transparent generated policy-contract cases, not representative model-quality evaluation. The ID covers the cases and policy identifier, not an executable signature."}


def generated_example(fixture):
    identifier,cases=benchmark(fixture)
    candidates=[]
    for slot in ("A","B"):
        rows=[]
        for i,case in enumerate(cases):
            event=case["event"]
            response={"outcome":"abstain","facts":None} if case["expected"]=="abstain" else {"outcome":"draft","facts":{k:event[k] for k in EvidencePacket.__dataclass_fields__}}
            if slot=="B" and i==0:response["facts"]["asset_id"]="GENERATED-MISMATCH"
            error=slot=="B" and i==1
            rows.append({"scenario_id":case["scenario_id"],"status":"error" if error else "ok","response":None if error else response,
                         "elapsed_ms":None if slot=="B" and i==2 else 20+i*5+(10 if slot=="B" else 0),"cost_usd":None if slot=="B" else 0})
        candidates.append({"slot":slot,"records":rows})
    return {"format_version":1,"benchmark_id":identifier,"input_origin":"generated_example","candidates":candidates}


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise EvaluationError("Duplicate object keys")
        result[key]=value
    return result


def _float(value):
    number=float(value)
    if not math.isfinite(number) or (number==0 and any(c in "123456789" for c in value.lower().split("e",1)[0])):raise EvaluationError("Non-finite or underflowed number")
    return number


def _number(value,maximum):
    if value is None:return None
    if type(value) not in (int,float) or not 0<=value<=maximum or not math.isfinite(value):raise EvaluationError("Invalid telemetry")
    return value


def _decode(raw):
    if not isinstance(raw,bytes) or not raw or len(raw)>MAX_BYTES:raise EvaluationError("Invalid input size")
    try:
        data=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=_unique,parse_float=_float,parse_constant=lambda _:(_ for _ in ()).throw(EvaluationError("Invalid number")))
    except (UnicodeError,ValueError,TypeError,RecursionError,OverflowError):
        raise EvaluationError("Use the bounded offline-evaluation JSON format") from None
    if not isinstance(data,dict) or set(data)!={"format_version","benchmark_id","input_origin","candidates"} or type(data["format_version"]) is not int or data["format_version"]!=1:
        raise EvaluationError("Invalid envelope")
    if data["input_origin"] not in ("generated_example","unverified_import"):raise EvaluationError("Invalid origin")
    if not isinstance(data["benchmark_id"],str):raise EvaluationError("Invalid benchmark")
    return data


def evaluate_upload(raw,fixture):
    data=_decode(raw);identifier,cases=benchmark(fixture)
    if data["benchmark_id"]!=identifier:raise StaleBenchmark("Benchmark changed; download the current cases before evaluating")
    expected={c["scenario_id"]:c for c in cases}
    candidates=data["candidates"]
    if not isinstance(candidates,list) or not 1<=len(candidates)<=4:raise EvaluationError("Use one to four candidate slots")
    seen=set();reports=[];measurements={}
    for candidate in candidates:
        if not isinstance(candidate,dict) or set(candidate)!={"slot","records"}:raise EvaluationError("Invalid candidate")
        slot=candidate["slot"]
        if not isinstance(slot,str) or slot not in SLOTS or slot in seen:raise EvaluationError("Invalid candidate slot")
        seen.add(slot);rows=candidate["records"]
        if not isinstance(rows,list) or not 1<=len(rows)<=len(cases):raise EvaluationError("Invalid record count")
        indexed={};latencies=[];costs=[]
        for row in rows:
            if not isinstance(row,dict) or set(row)!={"scenario_id","status","response","elapsed_ms","cost_usd"}:raise EvaluationError("Invalid record")
            name=row["scenario_id"]
            if not isinstance(name,str) or name not in expected or name in indexed:raise EvaluationError("Unknown or duplicate scenario")
            if row["status"] not in ("ok","error") or (row["status"]=="error" and row["response"] is not None):raise EvaluationError("Invalid execution status")
            elapsed=_number(row["elapsed_ms"],600000);cost=_number(row["cost_usd"],1000)
            if cost is not None and Decimal(str(cost)).as_tuple().exponent < -8:raise EvaluationError("Use at most eight cost decimal places")
            indexed[name]=row
            if elapsed is not None:latencies.append(elapsed)
            if cost is not None:costs.append(cost)
        results=[];timed={}
        for name,case in expected.items():
            row=indexed.get(name)
            result={"scenario_id":name,"expected_policy_decision":case["expected"],"actual_policy_decision":None,"reason":"missing_record","policy_match":False}
            if row is not None and row["status"]=="error":result["reason"]="reported_execution_error"
            elif row is not None:
                response=row["response"]
                gate=governed_summary(case["event"],case["asset"],provider=lambda _,value=response:value)["governance"]
                result.update(actual_policy_decision=gate["decision"],reason=gate["reason"],policy_match=gate["decision"]==case["expected"])
                if row["elapsed_ms"] is not None:timed[name]=row["elapsed_ms"]
            results.append(result)
        measurements[slot]=timed;latencies.sort()
        reports.append({"slot":slot,"expected":len(cases),"submitted":len(indexed),"missing":len(cases)-len(indexed),
                        "policy_matches":sum(r["policy_match"] for r in results),"execution_errors":sum(r["status"]=="error" for r in rows),
                        "latency":{"samples":len(latencies),"missing_samples":len(rows)-len(latencies),"median_ms":median(latencies) if latencies else None,
                                   "p95_nearest_rank_ms":latencies[math.ceil(.95*len(latencies))-1] if latencies else None},
                        "declared_cost_usd":{"samples":len(costs),"missing_samples":len(rows)-len(costs),"total":round(math.fsum(costs),8) if costs else None},
                        "results":results})
    comparisons=[]
    for a,b in combinations(sorted(measurements),2):
        common=sorted(set(measurements[a])&set(measurements[b]))
        differences=[measurements[a][k]-measurements[b][k] for k in common]
        comparisons.append({"first":a,"second":b,"paired_completed_scenarios":len(common),
                            "median_first_minus_second_ms":median(differences) if differences else None})
    return {"format_version":1,"classification":"private_imported_ai_contract_evaluation","benchmark_id":identifier,"policy":POLICY,
            "input_origin":data["input_origin"],"candidates":sorted(reports,key=lambda r:r["slot"]),"paired_latency":comparisons,
            "model_execution_verified":False,"telemetry_verified":False,"representative_model_accuracy_established":False,
            "input_retained":False,"external_provider_connections":0,"enterprise_release_approved":False,"production_ready":False,
            "scope":"Transient uploaded replies against transparent generated policy cases. Missing/error records receive no policy-match credit. Errors are not credited as abstentions. Latency includes reported error timings; paired deltas use common status-ok rows only. Costs and timings are unverified declarations; absent values are not zero. No model execution, controlled performance comparison, real-world accuracy or release approval is established. Candidate replies and user strings are omitted."}
