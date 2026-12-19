"""Disposable local dashboard GET rehearsal; no browser, network targets or external data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from securecloud.app import create_app

REPORTS = {
    "health":"/api/health","inventory":"/api/inventory","cases":"/api/cases",
    "workspace":"/api/workspace","report":"/api/report","drafts":"/api/drafts",
    "evaluation":"/api/evaluation","cloud":"/api/cloud","identity":"/api/identity",
    "aiGovernance":"/api/ai-governance","connectors":"/api/cloud-connectors",
    "architecture":"/api/architecture-governance","lifecycle":"/api/service-lifecycle",
    "continuity":"/api/continuity","grc":"/api/grc","architectureMap":"/api/architecture-map",
    "executivePlan":"/api/executive-plan","itsm":"/api/itsm",
    "dataGovernance":"/api/data-governance","finops":"/api/finops","assessment":"/api/architecture-assessment","deliveryPlan":"/api/delivery-plan","businessValue":"/api/business-value","servicePerformance":"/api/service-performance","technologyStandards":"/api/technology-standards",
}


def snapshot():
    with TemporaryDirectory() as tmp:
        with TestClient(create_app(Path(tmp)/"portfolio.sqlite")) as client:
            results={}
            for key, path in REPORTS.items():
                response=client.get(path)
                if response.status_code!=200:
                    raise RuntimeError(f"Local report failed: {path}")
                results[key]=response.json()
            return results


if __name__=="__main__":
    print(json.dumps(snapshot(),ensure_ascii=False))
