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

    def _render_with_profile(self, metrics, **overrides):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp)
            for name in ("theme.json", "README.template.md"):
                (cfg / name).write_text((CONFIG / name).read_text())
            profile = json.loads((CONFIG / "profile.json").read_text())
            profile.update(overrides)
            (cfg / "profile.json").write_text(json.dumps(profile))
            return render_all(metrics, cfg)[0]

    def test_numbers_rendered_once(self):
        overview = self.assets["assets/analytics/overview-dark.svg"]
        self.assertIn(f"{self.view['lifetime']:,}", overview)
        self.assertIn(f">{self.view['total365']:,}<", overview)
        self.assertIn(f">{self.view['streaks']['longest']} d<", overview)
        self.assertNotIn("Active days", overview)

    def test_public_counts_below_minimum_are_omitted(self):
        m = synthetic_metrics()
        m["public_totals"].update(stars=0, pull_requests_reviewed=0, issues_opened=0)
        overview = self._render_with_profile(m, overview={"public_minimum": 1})["assets/analytics/overview-dark.svg"]
        self.assertNotIn("Stars received", overview)
        self.assertNotIn("Pull requests reviewed", overview)
        self.assertIn("Pull requests opened", overview)
        self.assertIn(">14<", overview)
        strict = self._render_with_profile(m, overview={"public_minimum": 13})["assets/analytics/overview-dark.svg"]
        self.assertIn("Pull requests opened", strict)
        self.assertNotIn("Pull requests merged", strict)  # 12 < 13
        none = self._render_with_profile(m, overview={"public_minimum": 1000})["assets/analytics/overview-dark.svg"]
        self.assertNotIn("Public activity", none)

    def test_profile_config_names_no_products(self):
        profile = json.loads((CONFIG / "profile.json").read_text())
        self.assertNotIn("products", profile)
        self.assertFalse(any(name.startswith(("portfolio/", "architecture/")) for name in ASSETS))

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
