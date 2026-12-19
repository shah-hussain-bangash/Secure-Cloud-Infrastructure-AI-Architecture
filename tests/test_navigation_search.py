"""Static portal integration contracts; behavioral mock checks run separately."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

STATIC = Path(__file__).resolve().parents[1] / "securecloud" / "static"

class NavParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.by_id = {}
        self.links = []
        self.inside_nav = False
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.by_id[attrs["id"]] = (tag, attrs)
        if tag == "nav" and attrs.get("id") == "workspace-navigation":
            self.inside_nav = True
        if self.inside_nav and tag == "a":
            self.links.append(attrs)
        if tag == "script":
            self.scripts.append(attrs)

    def handle_endtag(self, tag):
        if tag == "nav":
            self.inside_nav = False

class NavigationSearchContracts(unittest.TestCase):
    def setUp(self):
        self.page = NavParser()
        self.page.feed((STATIC / "index.html").read_text(encoding="utf-8"))

    def test_progressive_enhancement_and_script_order(self):
        panel = self.page.by_id["navigation-search-panel"][1]
        self.assertIn("hidden", panel)
        self.assertIn({"src":"/navigation-search.js","defer":None},self.page.scripts)
        self.assertLess([s.get("src") for s in self.page.scripts].index("/app.js"),
                        [s.get("src") for s in self.page.scripts].index("/navigation-search.js"))

    def test_input_clear_status_accessibility(self):
        tag, attrs = self.page.by_id["navigation-search"]
        self.assertEqual(tag, "input")
        self.assertEqual(attrs["type"], "search")
        self.assertEqual(attrs["aria-describedby"], "navigation-search-status")
        status = self.page.by_id["navigation-search-status"][1]
        self.assertEqual(status["role"], "status")
        self.assertEqual(status["aria-live"], "polite")
        self.assertEqual(self.page.by_id["navigation-search-clear"][1]["type"], "button")

    def test_all_29_local_targets_preserved(self):
        targets = [a["href"][1:] for a in self.page.links]
        self.assertEqual(len(targets), 29)
        self.assertEqual(len(set(targets)), 29)
        for t in targets:
            self.assertIn(t, self.page.by_id)
        aliases = {a["href"]:a.get("data-search","") for a in self.page.links}
        self.assertIn("physical security", aliases["#service-lifecycle"])
        self.assertIn("Azure", aliases["#cloud"])

    def test_hidden_rules_and_focus_fallback(self):
        css = (STATIC / "style.css").read_text(encoding="utf-8")
        self.assertIn("#workspace-navigation .nav-group a[hidden]{display:none}",css)
        self.assertIn(".navigation-search-field input{font-size:16px}",css)
        js = (STATIC / "app.js").read_text(encoding="utf-8")
        self.assertIn('navigation.querySelector("a:not([hidden])")',js)

