"""Conceptual architecture map contracts; no real infrastructure connectivity."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.architecture_governance import load_architecture_catalog, architecture_report
from securecloud.architecture_map import conceptual_map

ROOT = Path(__file__).resolve().parents[1]


class ConceptualMapTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_architecture_catalog(ROOT / "fixtures/architecture-governance.json")
        self.map = conceptual_map(self.catalog)
        self.nodes = [n for g in self.map["groups"] for n in g["domains"]]

    def test_group_domain_and_requirement_totals(self):
        self.assertEqual(self.map["summary"], {"groups":3,"domains":11,"total":27,"local_verified":9,"rehearsal_only":7,"proposed":11})
        self.assertEqual([len(g["domains"]) for g in self.map["groups"]],[3,5,3])
        self.assertEqual(len({n["domain"] for n in self.nodes}),11)

    def test_every_reference_reconciles(self):
        source = architecture_report(self.catalog)
        actual = [r for n in self.nodes for r in n["requirements"]]
        self.assertCountEqual([r["id"] for r in actual],[r["id"] for r in source["requirements"]])
        for node in self.nodes:
            expected = next(d for d in source["domains"] if d["domain"] == node["domain"])
            self.assertEqual(node["counts"],{k:v for k,v in expected.items() if k!="domain"})
            for r in node["requirements"]:
                original = next(x for x in source["requirements"] if x["id"]==r["id"])
                self.assertEqual(r["status"],original["status"])
                self.assertEqual(r["evidence_or_gate"],original["evidence_or_gate"])

    def test_scope_and_source_not_mutated(self):
        before = self.catalog.model_dump()
        self.assertEqual(self.map,conceptual_map(self.catalog))
        self.assertEqual(before,self.catalog.model_dump())
        self.assertEqual(self.map["classification"],"synthetic")
        self.assertFalse(self.map["production_approved"])
        self.assertIn("No actual topology",self.map["scope"])

    def test_missing_domain_rejected(self):
        modified = self.catalog.model_copy(deep=True)
        modified.requirements = [r for r in modified.requirements if r.domain!="Cloud"]
        with self.assertRaises(ValueError):
            conceptual_map(modified)

    def test_read_only_endpoint_and_ui_contract(self):
        with TemporaryDirectory() as tmp:
            app=create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                before=client.get("/api/cases").json()
                response=client.get("/api/architecture-map")
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),self.map)
                self.assertEqual(before,client.get("/api/cases").json())
                self.assertEqual([r.methods for r in app.routes if getattr(r,"path",None)=="/api/architecture-map"],[{"GET"}])
                html=client.get("/").text
                js=client.get("/app.js").text
                for token in ('href="#architecture-map"','id="map-scope" role="status"','id="map-groups"','id="map-detail-rows"','id="map-related-link"'):
                    self.assertIn(token,html)
                for token in ('api("/api/architecture-map")','renderArchitectureMap(architectureMap);','invalidateArchitectureMap();','setAttribute("aria-pressed"','el("map-related-link").href='):
                    self.assertIn(token,js)
