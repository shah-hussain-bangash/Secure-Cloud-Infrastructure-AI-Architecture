"""Transient fictional cloud snapshot comparison; never discovers or mutates resources."""
from datetime import timedelta
import hashlib
import json
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,ValidationError
from .cloud_connectors import PROVIDERS,FIELDS,SCOPE,MAX_AGE,timestamp

MAX_BYTES=131072
POLICY="offline-cloud-comparison-v1"


class SnapshotError(ValueError):
    pass


class StaleCatalog(SnapshotError):
    pass


class Snapshot(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    provider:Literal["Azure","AWS","GCP"]
    classification:Literal["synthetic"]
    scope:Literal["CAMPUS-DEMO-A"]
    observed_at:str=Field(min_length=1,max_length=64)
    completeness:Literal["complete","partial"]
    records:list[dict[str,str]]=Field(max_length=20)


class Upload(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    format_version:int=Field(ge=1,le=1,strict=True)
    catalog_id:str=Field(pattern=r"^[0-9a-f]{64}$")
    input_origin:Literal["generated_example","unverified_import"]
    batches:list[Snapshot]=Field(min_length=1,max_length=3)


def catalog(planning,fixture):
    resources=sorted([{k:r[k] for k in ("id","provider","kind","owner")} for r in planning["resources"]],key=lambda r:(PROVIDERS.index(r["provider"]),r["id"]))
    basis={"format_version":1,"policy":POLICY,"scope":SCOPE,"reference_at":fixture["reference_at"],
           "max_age_seconds":int(MAX_AGE.total_seconds()),"fictional_provider_fields":FIELDS,"expected_resources":resources}
    ident=hashlib.sha256(json.dumps(basis,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {**basis,"catalog_id":ident,"classification":"generated_cloud_comparison_catalog",
            "limits":{"max_bytes":MAX_BYTES,"max_batches":3,"max_records_per_batch":20},
            "scope_note":"Fixed generated scope and scenario clock; fictional field names are not vendor API schemas. This hash binds catalog data, not an executable signature."}


def generated_example(planning,fixture):
    reference=timestamp(fixture["reference_at"]);batches=[]
    for provider in PROVIDERS:
        keys=FIELDS[provider]
        rows=[dict(zip(keys,(r["id"],r["kind"],r["owner"]))) for r in planning["resources"] if r["provider"]==provider]
        if provider=="Azure":
            rows[0][keys[2]]="GENERATED-CHANGED-OWNER"
            rows=rows[:1]+[dict(zip(keys,("GENERATED-UNEXPECTED",rows[0][keys[1]],"Generated team")))]
        elif provider=="AWS":
            rows=rows[:1]
        batches.append({"provider":provider,"classification":"synthetic","scope":SCOPE,
                        "observed_at":(reference-MAX_AGE-timedelta(seconds=1)).isoformat() if provider=="GCP" else reference.isoformat(),
                        "completeness":"partial" if provider=="AWS" else "complete","records":rows})
    return {"format_version":1,"catalog_id":catalog(planning,fixture)["catalog_id"],"input_origin":"generated_example","batches":batches}


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise SnapshotError("Duplicate object keys")
        result[key]=value
    return result


def _constant(_):
    raise SnapshotError("Non-finite JSON number")


def _decode(raw):
    if not isinstance(raw,bytes) or not raw or len(raw)>MAX_BYTES:raise SnapshotError("Invalid input size")
    try:
        data=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=_unique,parse_constant=_constant)
        upload=Upload.model_validate(data)
        seen=set()
        for batch in upload.batches:
            if batch.provider in seen:raise SnapshotError("Duplicate provider")
            seen.add(batch.provider);timestamp(batch.observed_at);ids=set()
            keys=FIELDS[batch.provider]
            for row in batch.records:
                if set(row)!=set(keys) or any(not 1<=len(v)<=128 or not v.strip() for v in row.values()):raise SnapshotError("Invalid record")
                if row[keys[0]] in ids:raise SnapshotError("Duplicate resource")
                ids.add(row[keys[0]])
        return upload
    except (UnicodeError,ValueError,TypeError,RecursionError,OverflowError,ValidationError):
        raise SnapshotError("Use the bounded generated cloud-snapshot JSON format") from None


def compare_upload(raw,planning,fixture):
    upload=_decode(raw);spec=catalog(planning,fixture)
    if upload.catalog_id!=spec["catalog_id"]:raise StaleCatalog("Cloud catalog changed; download the current example before comparing")
    reference=timestamp(fixture["reference_at"]);batches={b.provider:b for b in upload.batches}
    providers=[];resources=[]
    for provider in PROVIDERS:
        expected={r["id"]:r for r in spec["expected_resources"] if r["provider"]==provider}
        batch=batches.get(provider);observed={};assessed=False
        if batch is None:status="not_supplied_example";reason="No batch supplied"
        else:
            age=reference-timestamp(batch.observed_at)
            if age<timedelta(0):status="future_example";reason="After the fixed scenario clock"
            elif age>MAX_AGE:status="stale_example";reason="Outside the fixed freshness window"
            else:
                assessed=True;status="compared_"+batch.completeness+"_example";reason="Compared against generated planning"
                keys=FIELDS[provider];observed={row[keys[0]]:row for row in batch.records}
        counts={name:0 for name in ("unchanged","changed","missing_from_complete","not_observed_in_partial","not_assessed")}
        for ident,planned in expected.items():
            changed=[]
            if not assessed:state="not_assessed"
            elif ident not in observed:state="missing_from_complete" if batch.completeness=="complete" else "not_observed_in_partial"
            else:
                row=observed[ident];_,kind,owner=FIELDS[provider]
                changed=[name for name,key in (("kind",kind),("owner",owner)) if row[key]!=planned[name]]
                state="changed" if changed else "unchanged"
            counts[state]+=1
            resources.append({"provider":provider,"id":ident,"assessment":state,"changed_fields":changed})
        providers.append({"provider":provider,"status":status,"reason":reason,"expected_resources":len(expected),
                          "records_supplied":len(batch.records) if batch else None,
                          "completeness":batch.completeness if batch else None,"counts":counts,
                          "unexpected_records_in_compared_batch":len(set(observed)-set(expected)) if assessed else None})
    summary={name:sum(p["counts"][name] for p in providers) for name in ("unchanged","changed","missing_from_complete","not_observed_in_partial","not_assessed")}
    summary.update(expected_resources=len(resources),fresh_example_batches=sum(p["status"].startswith("compared_") for p in providers),
                   unexpected_records_in_compared_batches=sum(p["unexpected_records_in_compared_batch"] or 0 for p in providers))
    return {"format_version":1,"classification":"private_offline_cloud_comparison","catalog_id":spec["catalog_id"],"input_origin":upload.input_origin,
            "reference_at":spec["reference_at"],"summary":summary,"providers":providers,"resources":resources,
            "live_connections":0,"operational_actions":0,"source_authorization_verified":False,
            "uploaded_records_retained":False,"resource_deletion_established":False,"enterprise_release_approved":False,"production_ready":False,
            "scope":"Transient comparison against generated planning and a fixed scenario clock. Missing-from-complete means absent from a self-declared complete upload, not a deleted cloud resource. Partial omissions, stale/future batches and absent providers do not establish missing resources. Unexpected counts cover fresh compared batches only. Only known generated IDs, controlled states and counts are returned; uploaded values/unknown IDs/timestamps are omitted. No provider call, source authorization, real cloud health or release approval is established."}
