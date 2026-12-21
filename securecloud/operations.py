"""Narrow local readiness and bounded, content-free app-instance API telemetry."""
from bisect import bisect_left
from contextlib import closing
from copy import deepcopy
import math
import sqlite3
from threading import Lock
from time import perf_counter
from .implementation import environment_status

TABLES=frozenset({"demo_workspace_binding","demo_case","demo_history","demo_draft","demo_draft_decision",
                  "demo_case_actor","demo_draft_actor","demo_review_actor","demo_case_request"})
BUCKETS=(1,5,10,50,100,500,1000,5000)
METHODS=frozenset({"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS"})


def database_probe(database):
    result={"kind":database.kind if database.kind in {"sqlite","postgresql"} else "unsupported","query_ok":False,"required_tables_present":False}
    try:
        if database.kind=="sqlite":
            # Never create missing storage or write to the active database.
            with closing(sqlite3.connect(database.path.resolve().as_uri()+"?mode=ro",uri=True,timeout=1)) as connection:
                connection.execute("PRAGMA query_only=ON")
                query=connection.execute("SELECT 1").fetchone()[0]
                names={r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ("+",".join("?" for _ in TABLES)+")",sorted(TABLES))}
        elif database.kind=="postgresql":
            with database.connect() as connection:
                connection.execute("SET TRANSACTION READ ONLY")
                connection.execute("SET LOCAL statement_timeout = '1000ms'")
                query=connection.execute("SELECT 1").fetchone()[0]
                names={r[0] for r in connection.execute("SELECT tablename FROM pg_tables WHERE schemaname=current_schema() AND tablename IN ("+",".join("?" for _ in TABLES)+")",sorted(TABLES)).fetchall()}
        else:
            return result
        result.update(query_ok=query==1,required_tables_present=TABLES<=names)
    except (OSError,sqlite3.Error,RuntimeError,ValueError):
        pass
    return result


def readiness_report(database,can_read_metrics=False):
    try:
        environment=environment_status()
    except Exception:
        environment={"available":False,"reference_environment_matches":False}
    probe=database_probe(database)
    checks={"database_query":probe["query_ok"],"required_tables":probe["required_tables_present"],
            "reference_environment":environment.get("reference_environment_matches") is True}
    return {"classification":"local_reference_readiness","ready_for_local_reference":all(checks.values()),
            "checks":checks,"database":probe,"environment":environment,"can_read_metrics":can_read_metrics,
            "model_connected":False,"cloud_connected":False,"production_ready":False,"enterprise_release_approved":False,
            "scope":"Narrow local prerequisite probe only: configured database SELECT 1, presence of nine required tables and direct reference versions. No data integrity, schema-column migration, provider health, hosted deployment or release certification."}


class OperationMetrics:
    """At most 64 declared route/method series plus one fixed overflow series."""
    def __init__(self):
        self._lock=Lock();self._started=perf_counter();self._routes=frozenset();self._rows={};self._dropped=0

    def configure_routes(self,routes):
        self._routes=frozenset(routes)

    def record(self,route,method,status,duration_ms):
        with self._lock:
            if type(duration_ms) not in (int,float) or not math.isfinite(duration_ms) or duration_ms<0:
                self._dropped+=1;return
            route=route if route in self._routes else "unresolved"
            method=method if method in METHODS else "OTHER"
            key=(route,method)
            if key not in self._rows and len(self._rows)>=64:key=("other_routes","OTHER")
            row=self._rows.setdefault(key,{"requests":0,"status_classes":{k:0 for k in ("2xx","3xx","4xx","5xx","other")},
                                           "header_ms_sum":0.0,"header_ms_max":0.0,"buckets":[0]*(len(BUCKETS)+1)})
            group=f"{status//100}xx" if type(status) is int and 200<=status<600 else "other"
            row["requests"]+=1;row["status_classes"][group]+=1
            row["header_ms_sum"]+=duration_ms;row["header_ms_max"]=max(row["header_ms_max"],duration_ms)
            row["buckets"][bisect_left(BUCKETS,duration_ms)]+=1

    @staticmethod
    def _summary(row):
        count=row["requests"];target=math.ceil(count*.95);seen=0;upper=None
        for index,n in enumerate(row["buckets"]):
            seen+=n
            if count and seen>=target:
                upper=BUCKETS[index] if index<len(BUCKETS) else None;break
        return {"requests":count,"status_classes":dict(row["status_classes"]),
                "mean_header_ms":round(row["header_ms_sum"]/count,3) if count else None,
                "max_header_ms":round(row["header_ms_max"],3) if count else None,
                "p95_header_bucket":f"<= {upper} ms" if upper is not None else "> 5000 ms" if count else "No samples",
                "duration_histogram":[{"upper_ms":bound,"count":n} for bound,n in zip((*BUCKETS,None),row["buckets"])]}

    def snapshot(self):
        with self._lock:
            rows=deepcopy(self._rows);dropped=self._dropped
        total={"requests":0,"status_classes":{k:0 for k in ("2xx","3xx","4xx","5xx","other")},
               "header_ms_sum":0.0,"header_ms_max":0.0,"buckets":[0]*(len(BUCKETS)+1)}
        for row in rows.values():
            total["requests"]+=row["requests"];total["header_ms_sum"]+=row["header_ms_sum"]
            total["header_ms_max"]=max(total["header_ms_max"],row["header_ms_max"])
            for group,n in row["status_classes"].items():total["status_classes"][group]+=n
            total["buckets"]=[a+b for a,b in zip(total["buckets"],row["buckets"])]
        return {"classification":"private_local_api_metrics","aggregation":"single_app_instance",
                "uptime_seconds":round(max(0,perf_counter()-self._started),3),"summary":self._summary(total),
                "series":[{"route_template":route,"method":method,**self._summary(row)} for (route,method),row in sorted(rows.items())],
                "series_limit":65,"invalid_duration_samples_dropped":dropped,"persistent":False,"production_ready":False,
                "scope":"In-memory API observations for this app instance only. Static requests and the metrics endpoint itself (including denied access) are excluded. Unresolved requests use one fixed label; extra route/method series share one overflow label. No URLs, queries, bodies, headers, subjects or case IDs are stored. Duration is ASGI time to response headers, not body completion or network latency; unhandled pre-header failures are timed to failure and recorded as inferred 500. Post-header body failures are not observed. P95 is a histogram upper bucket, not an exact percentile. Restart/new instances reset counters; workers are not combined. Not a security audit, durable monitoring or SLA result."}
