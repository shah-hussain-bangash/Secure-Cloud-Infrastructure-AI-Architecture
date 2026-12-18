"""Measure a disposable synthetic workspace. Never connects to a user database or network."""
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory
import json
import platform
import sqlite3
from time import perf_counter
from statistics import median
from importlib.metadata import version

from fastapi.testclient import TestClient
from securecloud.app import create_app

def measure():
    with TemporaryDirectory(prefix="securecloud-synthetic-") as tmp:
        root = Path(tmp)
        db_file = root / "source.sqlite3"
        backup_file = root / "snapshot.sqlite3"
        restore_file = root / "restored.sqlite3"
        with TestClient(create_app(db_file)) as client:
            # Fixed fictional case, no user database or external system.
            case = client.post("/api/cases",json={"event_id":"EVT-DEMO-02","note":"Synthetic rehearsal note"})
            assert case.status_code == 201
            cid = case.json()["id"]
            draft = client.post(f"/api/cases/{cid}/drafts",json={})
            assert draft.status_code == 201
            review = client.post(f"/api/cases/{cid}/drafts/1/review",json={"decision":"accepted_demo","rationale":"Synthetic rehearsal example"})
            assert review.status_code == 200
            baseline = {path:client.get(path).json() for path in ("/api/cases","/api/drafts","/api/report")}
            results = []
            for path in ("/api/health","/api/inventory","/api/workspace","/api/cloud","/api/report","/api/drafts","/api/evaluation"):
                client.get(path)  # warmup outside the measured set
                durations=[]
                for _ in range(30):
                    start=perf_counter()
                    response=client.get(path)
                    durations.append((perf_counter()-start)*1000)
                    assert response.status_code==200
                sorted_times=sorted(durations)
                p95=sorted_times[(95*len(sorted_times)+99)//100-1]
                results.append({"endpoint":path,"samples":30,"median_ms":round(median(durations),3),"p95_ms":round(p95,3)})
            evaluation=client.get("/api/evaluation").json()
        start=perf_counter()
        with closing(sqlite3.connect(db_file)) as source, closing(sqlite3.connect(backup_file)) as destination:
            source.backup(destination)
        backup_ms=(perf_counter()-start)*1000
        start=perf_counter()
        with closing(sqlite3.connect(backup_file)) as source, closing(sqlite3.connect(restore_file)) as destination:
            source.backup(destination)
        with TestClient(create_app(restore_file)) as restored:
            after={path:restored.get(path).json() for path in baseline}
        restore_ms=(perf_counter()-start)*1000
        with closing(sqlite3.connect(restore_file)) as restored_db:
            integrity=restored_db.execute("PRAGMA integrity_check").fetchone()[0]
        assert baseline==after and integrity=="ok", "Synthetic restore mismatch"
        return {
            "scope":"Disposable generated records, in-process TestClient, sequential requests; no network load or user database.",
            "python":platform.python_version(),"platform":platform.system(),"architecture":platform.machine(),
            "fastapi":version("fastapi"),"sqlite":sqlite3.sqlite_version,
            "performance":{"method":"30 sequential warm samples per endpoint; wall-clock milliseconds, nearest-rank p95", "results":results},
            "recovery":{"backup_ms":round(backup_ms,3),"restore_and_check_ms":round(restore_ms,3),
                        "snapshot_bytes":backup_file.stat().st_size,"snapshot_matches":baseline==after,"integrity":integrity,
                        "scope":"Synthetic records at snapshot boundary only; no post-snapshot loss scenario and no production RTO/RPO assurance."},
            "deterministic_contract":{"passed":evaluation["passed"],"total":evaluation["total"],"scope":evaluation["limitation"]}
        }

if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
