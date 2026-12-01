import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.helpers import CONFIG, ROOT, synthetic_metrics
from profilekit.generator import ASSETS, MODES, render_all, render_readme, write_outputs
from profilekit.safety import UnsafeContent, validate_svg
from profilekit.validation import check_assets, check_readme, theme_palette

THEME = json.loads((CONFIG / "theme.json").read_text())


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = synthetic_metrics()
        cls.assets, cls.view = render_all(cls.metrics, CONFIG)

    def test_every_asset_in_both_themes(self):
        self.assertEqual(len(self.assets), len(ASSETS) * len(MODES))
        for name in ASSETS:
            for mode in MODES:
                validate_svg(self.assets[f"assets/{name}-{mode}.svg"])

    def test_rendering_is_deterministic(self):
        again, _ = render_all(json.loads(json.dumps(self.metrics)), CONFIG)
        self.assertEqual(again, self.assets)

    def test_theme_consistency(self):
        extra = {"#3572A5", "#89E051"}  # language colours from the synthetic metrics
        for rel, svg in self.assets.items():
            mode = "dark" if rel.endswith("-dark.svg") else "light"
            colors = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", svg)}
            self.assertLessEqual(colors, theme_palette(THEME, mode) | extra, rel)

    def test_themes_differ(self):
        for name in ASSETS:
            self.assertNotEqual(self.assets[f"assets/{name}-dark.svg"], self.assets[f"assets/{name}-light.svg"])

    def test_header_animation_respects_reduced_motion(self):
        svg = self.assets["assets/identity/header-dark.svg"]
        self.assertIn("prefers-reduced-motion", svg)

    def test_numbers_rendered(self):
        overview = self.assets["assets/analytics/overview-dark.svg"]
        self.assertIn(f"{self.view['lifetime']:,}", overview)
        self.assertIn(">14<", overview)  # public PRs opened

    def test_zero_public_counts_are_omitted(self):
        m = synthetic_metrics()
        m["public_totals"].update(stars=0, pull_requests_reviewed=0, issues_opened=0)
        assets, _ = render_all(m, CONFIG)
        overview = assets["assets/analytics/overview-dark.svg"]
        self.assertNotIn("Stars received", overview)
        self.assertNotIn("Pull requests reviewed", overview)
        self.assertIn("Pull requests opened", overview)
        self.assertIn("Active days", overview)

    def test_featured_work_shows_optional_case_study_fields(self):
        self.assertNotIn("ROLE", self.assets["assets/portfolio/products-dark.svg"])
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            for name in ("theme.json", "README.template.md"):
                (cfg / name).write_text((CONFIG / name).read_text())
            profile = json.loads((CONFIG / "profile.json").read_text())
            profile["products"][0].update(summary="A sample product.", role="Lead", stack=["Java"], status="Live")
            (cfg / "profile.json").write_text(json.dumps(profile))
            svg = render_all(self.metrics, cfg)[0]["assets/portfolio/products-dark.svg"]
        for expected in ("ROLE", "A sample product.", ">Java<", "LIVE"):
            self.assertIn(expected, svg)

    def test_achievements_distinguish_official_and_custom(self):
        svg = self.assets["assets/achievements/achievements-light.svg"]
        self.assertIn("SOURCE: PUBLIC GITHUB PROFILE", svg)
        self.assertIn("CUSTOM · NOT ISSUED BY GITHUB", svg)

    def test_missing_data_shows_unavailable_not_zero(self):
        m = synthetic_metrics()
        m["achievements"] = {"available": False, "items": []}
        m["languages"] = {"source_repositories": 0, "items": []}
        assets, _ = render_all(m, CONFIG)
        self.assertIn("Unavailable", assets["assets/achievements/achievements-dark.svg"])
        self.assertIn("Not enough public source code", assets["assets/analytics/engineering-dark.svg"])

    def test_empty_calendar_renders(self):
        m = synthetic_metrics()
        m["calendar"]["counts"] = [0] * len(m["calendar"]["counts"])
        m["public_activity_by_day"] = {}
        assets, view = render_all(m, CONFIG)
        self.assertEqual(view["total365"], 0)
        self.assertIn("0 active days", assets["assets/contributions/snake-dark.svg"])

    def test_hostile_profile_strings_escaped(self):
        m = synthetic_metrics()
        m["achievements"]["items"][0]["name"] = 'Pull & "Shark" <x>'
        assets, _ = render_all(m, CONFIG)
        self.assertIn("Pull &amp; &quot;Shark&quot; &lt;x&gt;", assets["assets/achievements/achievements-dark.svg"])


class ReadmeTests(unittest.TestCase):
    def test_readme_references_and_alt_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            written = write_outputs(root, synthetic_metrics(), CONFIG)
            self.assertEqual(len(written), len(ASSETS) * 2)
            self.assertEqual(check_readme(root), [])
            self.assertEqual(check_assets(root, THEME, {"#3572A5", "#89E051"}), [])
            readme = (root / "README.md").read_text()
            self.assertIn('media="(prefers-color-scheme: dark)"', readme)
            self.assertNotIn("http://", readme.replace("http://www.w3.org", ""))

    def test_unknown_asset_rejected(self):
        with self.assertRaises(UnsafeContent):
            render_readme("{{asset:nope/x|alt}}", render_all(synthetic_metrics(), CONFIG)[1])

    def test_conditional_blocks(self):
        view = render_all(synthetic_metrics(), CONFIG)[1]
        tpl = "a{{if:has_public_code}}\nB\n{{endif:has_public_code}}\nc"
        self.assertEqual(render_readme(tpl, view), "aB\nc")
        m = synthetic_metrics()
        m["languages"] = {"source_repositories": 0, "items": []}
        self.assertEqual(render_readme(tpl, render_all(m, CONFIG)[1]), "ac")
        with self.assertRaises(UnsafeContent):
            render_readme("{{if:nope}}x{{endif:nope}}", view)

    def test_profile_links_validated(self):
        view = render_all(synthetic_metrics(), CONFIG)[1]
        self.assertIn("](https://", render_readme("{{links}}", view))
        view["profile"] = {**view["profile"], "links": [{"label": "x", "url": "javascript:alert(1)"}]}
        with self.assertRaises(UnsafeContent):
            render_readme("{{links}}", view)

    def test_check_readme_flags_missing_and_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text('<img src="assets/x/missing-dark.svg"><img src="https://example.com/x.svg">')
            errors = check_readme(root)
            self.assertTrue(any("missing asset" in e for e in errors))
            self.assertTrue(any("non-local" in e for e in errors))

    def test_committed_readme_is_valid(self):
        self.assertEqual(check_readme(ROOT), [])


if __name__ == "__main__":
    unittest.main()
