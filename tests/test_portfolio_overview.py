"""Integrated local report and consolidated overview contracts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from html.parser import HTMLParser
import re
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app
from scripts.portfolio_overview_snapshot import REPORTS,snapshot


class PortfolioOverviewTests(unittest.TestCase):
    def test_all_dashboard_get_reports(self):
        result=snapshot()
        self.assertEqual(len(result),22)
        self.assertEqual(set(result),set(REPORTS))
        self.assertEqual(result["health"]["status"],"available")

    def test_source_metrics_reconcile(self):
        r=snapshot()
        self.assertEqual(r["architectureMap"]["summary"]["domains"],11)
        self.assertEqual(r["architecture"]["summary"]["total"],27)
        self.assertEqual(r["architectureMap"]["summary"]["total"],r["architecture"]["summary"]["total"])
        self.assertEqual(r["grc"]["summary"]["risks"],8)
        self.assertEqual(r["itsm"]["summary"]["services"],len(r["continuity"]["services"]))
        self.assertEqual(r["finops"]["summary"]["resources"],6)
        self.assertEqual(r["dataGovernance"]["summary"]["catalog_entries"],5)
        self.assertEqual(r["aiGovernance"]["summary"]["total"],16)
        self.assertEqual(r["aiGovernance"]["summary"]["passed"],16)

    def test_scope_is_not_readiness_score(self):
        r=snapshot()
        for key in ("architectureMap","grc","itsm","finops","dataGovernance","continuity"):
            self.assertFalse(r[key]["production_approved"])
        self.assertFalse(r["architecture"]["production_ready"])
        self.assertFalse(r["aiGovernance"]["model_inference"])

    def test_overview_and_report_bindings(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp)/"demo.sqlite")) as client:
                html=client.get("/").text
                js=client.get("/app.js").text
                for token in ('id="portfolio-status" role="status"','id="portfolio-metrics"','class="portfolio-tour"','class="portfolio-capabilities"'):
                    self.assertIn(token,html)
                refresh=js.split("async function loadWorkspace()",1)[1].split("el(\"health\").textContent=h.status",1)[0]
                self.assertEqual(set(re.findall(r'api\("(/api/[^"]+)"\)',refresh)),set(REPORTS.values()))
                self.assertIn("renderPortfolioOverview({architecture,architectureMap,grc,itsm,finops,dataGovernance,aiGovernance,continuity});",js)
                self.assertIn("invalidatePortfolioOverview();",js)

    def test_guided_links_resolve_to_existing_sections(self):
        class Parser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.ids=set()
                self.links=[]
            def handle_starttag(self,tag,attrs):
                a=dict(attrs)
                if "id" in a: self.ids.add(a["id"])
                if tag=="a" and a.get("href","").startswith("#"): self.links.append(a["href"][1:])
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp)/"demo.sqlite")) as client:
                p=Parser()
                p.feed(client.get("/").text)
                self.assertTrue(set(p.links)<=p.ids)
