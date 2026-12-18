"""Static/test-runner responsive contracts; real geometry is measured separately."""
from pathlib import Path
import unittest
from scripts.verify_responsive_frames import WIDTHS, PAGES, probe_html

ROOT = Path(__file__).resolve().parents[1]/"securecloud"/"static"

class ResponsiveContracts(unittest.TestCase):
    def test_navigation_breakpoint_alignment(self):
        css=(ROOT/"style.css").read_text()
        js=(ROOT/"app.js").read_text()
        self.assertIn('@media(max-width:850px){.layout{display:block}',css)
        self.assertIn('matchMedia("(max-width: 850px)")',js)
        self.assertNotIn('matchMedia("(max-width: 700px)")',js)

    def test_narrow_forms_and_tables(self):
        css=(ROOT/"style.css").read_text()
        self.assertIn('.table-wrap{max-width:100%;min-width:0}',css)
        self.assertIn('.password-wrap input{flex:1 1 0;width:auto}',css)
        self.assertIn('.signin-form-card input{font-size:16px}',css)
        self.assertIn('@media(max-width:480px)',css)
        self.assertIn('@media(max-width:360px)',css)

    def test_frame_probe_has_exact_viewports_and_local_paths(self):
        for width in WIDTHS:
            for page,route in PAGES.items():
                with self.subTest(page=page,width=width):
                    html=probe_html(page,width)
                    self.assertIn(f'width="{width}" height="844" src="{route}"',html)
                    self.assertIn('w.innerWidth',html)
                    self.assertIn('root.scrollWidth<=client+1',html)
                    self.assertIn("fetch('/__frame_result'",html)
                    self.assertNotIn('https://',html)

    def test_probe_is_not_served_by_production_demo_router(self):
        source=(ROOT.parent/'app.py').read_text()
        self.assertNotIn('/__frame_result',source)
        self.assertNotIn('/__frame/{name}/{width}',source)
