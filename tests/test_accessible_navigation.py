"""Markup and static-contract tests for responsive navigation."""
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app


class Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes = []

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class NavigationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.client = TestClient(create_app(Path(temp.name) / "navigation.sqlite"))
        self.addCleanup(self.client.close)
        self.html = self.client.get("/").text
        self.nodes = Elements()
        self.nodes.feed(self.html)
        self.by_id = {a["id"]: (t, a) for t, a in self.nodes.nodes if "id" in a}

    def test_native_button_with_governed_navigation_target(self):
        tag, attrs = self.by_id["navigation-toggle"]
        self.assertEqual(tag, "button")
        self.assertEqual(attrs["type"], "button")
        self.assertEqual(attrs["aria-expanded"], "true")
        self.assertIn("hidden", attrs)
        target, target_attrs = self.by_id[attrs["aria-controls"]]
        self.assertEqual(target, "nav")
        self.assertEqual(target_attrs["aria-label"], "Workspace")
        self.assertNotIn("hidden", target_attrs)

    def test_all_fragment_destinations_present(self):
        for tag, attrs in self.nodes.nodes:
            if tag == "a" and attrs.get("href", "").startswith("#"):
                with self.subTest(target=attrs["href"]):
                    self.assertIn(attrs["href"][1:], self.by_id)

    def test_navigation_and_focus_bindings(self):
        js = self.client.get("/app.js").text
        css = self.client.get("/style.css").text
        self.assertIn('navigationToggle.setAttribute("aria-expanded",String(open))', js)
        self.assertIn('event.key==="Escape"', js)
        self.assertIn('heading.focus({preventScroll:true})', js)
        self.assertIn('narrowViewport.addEventListener("change",syncNavigation)', js)
        self.assertIn('#workspace-navigation[hidden]{display:none}', css)
        self.assertIn('.table-wrap:focus-visible', css)

    def test_internal_navigation_preserves_history_before_focus(self):
        js = self.client.get("/app.js").text
        handler=js.split("function navigateWorkspace(",1)[1].split('document.addEventListener("click"',1)[0]
        self.assertIn('if(event.defaultPrevented||event.button!==0||event.metaKey||event.ctrlKey||event.shiftKey||event.altKey)return;',handler)
        self.assertLess(handler.index('event.preventDefault()'),handler.index('history.pushState(null,"",href)'))
        self.assertLess(handler.index('history.pushState(null,"",href)'),handler.index('heading.focus({preventScroll:true})'))
        self.assertIn('markNavigation()',handler)
