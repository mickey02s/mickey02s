import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.helpers import CONFIG, ROOT, synthetic_metrics
from profilekit.components import LAYOUTS, MIN_TEXT
from profilekit.generator import ASSETS, MEDIA, MODES, picture, render_all, render_readme, write_outputs
from profilekit.safety import UnsafeContent, validate_svg
from profilekit.validation import check_assets, check_readme, theme_palette

THEME = json.loads((CONFIG / "theme.json").read_text())
EXTRA = {"#3572A5", "#89E051"}  # language colours in the synthetic metrics

# README column width measured on github.com/<user> for a given viewport width.
MEASURED = {320: 238, 375: 293, 390: 308, 430: 348, 600: 518, 767: 685, 768: 398, 1011: 641,
            1012: 578, 1024: 590, 1133: 699, 1134: 700, 1280: 846, 1440: 846}


def _matches(query: str, width: int, dark: bool, reduced: bool = False) -> bool:
    """Evaluate the small media-query subset the README uses."""
    for alternative in query.split(","):
        ok = True
        for feat, value in re.findall(r"\(([a-z-]+):\s*([a-z0-9]+)\)", alternative):
            if feat == "max-width":
                ok &= width <= int(value[:-2])
            elif feat == "min-width":
                ok &= width >= int(value[:-2])
            elif feat == "prefers-color-scheme":
                ok &= (value == "dark") == dark
            elif feat == "prefers-reduced-motion":
                ok &= reduced
        if ok:
            return True
    return False


def chosen(markup: str, width: int, dark: bool, reduced: bool = False) -> str:
    for media, src in re.findall(r'<source media="([^"]+)" srcset="([^"]+)">', markup):
        if _matches(media, width, dark, reduced):
            return src
    return re.search(r'<img [^>]*src="([^"]+)"', markup).group(1)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = synthetic_metrics()
        cls.assets, cls.view = render_all(cls.metrics, CONFIG)

    def get(self, name, layout="wide", mode="dark"):
        return self.assets[f"assets/{name}-{layout}-{mode}.svg"]

    def test_every_asset_layout_and_theme(self):
        self.assertEqual(len(self.assets), len(ASSETS) * len(LAYOUTS) * len(MODES))
        for rel, svg in self.assets.items():
            validate_svg(svg, rel)

    def test_canvas_width_matches_layout(self):
        for rel, svg in self.assets.items():
            layout = re.search(r"-(narrow|medium|wide)-", rel).group(1)
            self.assertIn(f'width="{LAYOUTS[layout]}"', svg[:200], rel)

    def test_minimum_text_size(self):
        for rel, svg in self.assets.items():
            sizes = [float(s) for s in re.findall(r'font-size="([0-9.]+)"', svg)]
            self.assertGreaterEqual(min(sizes), MIN_TEXT, rel)

    def test_rendering_is_deterministic(self):
        again, _ = render_all(json.loads(json.dumps(self.metrics)), CONFIG)
        self.assertEqual(again, self.assets)

    def test_theme_consistency(self):
        for rel, svg in self.assets.items():
            mode = "dark" if rel.endswith("-dark.svg") else "light"
            colors = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", svg)}
            self.assertLessEqual(colors, theme_palette(THEME, mode) | EXTRA, rel)

    def test_themes_differ(self):
        for name in ASSETS:
            self.assertNotEqual(self.get(name, mode="dark"), self.get(name, mode="light"))

    def test_animations_respect_reduced_motion(self):
        for name in ("identity/header", "architecture/architecture", "contributions/snake"):
            self.assertIn("prefers-reduced-motion", self.get(name), name)
        self.assertIn(".snake{display:none}", self.get("contributions/snake"))

    def test_overview_separates_scopes(self):
        svg = self.get("analytics/overview")
        self.assertIn("ALL CONTRIBUTIONS", svg)
        self.assertIn("PUBLIC REPOSITORIES · ALL TIME", svg)
        self.assertIn(f"{self.view['lifetime']:,}", svg)
        self.assertIn(">14<", svg)  # public PRs opened, in the public-only section
        public_at = svg.index("PUBLIC REPOSITORIES · ALL TIME")
        self.assertGreater(svg.index(">14<"), public_at)
        self.assertNotIn("Total pull requests", svg)

    def test_heatmap_legend_is_not_colour_only(self):
        t1, t2, t3 = self.view["thresholds"]
        svg = self.get("contributions/heatmap")
        self.assertIn(f"1–{t1}", svg)
        self.assertIn(f"{t3 + 1}+", svg)

    def test_achievements_official_first_and_no_inferred_counts(self):
        svg = self.get("achievements/achievements")
        self.assertIn("OFFICIAL · ISSUED BY GITHUB", svg)
        self.assertIn("CUSTOM MILESTONES", svg)
        self.assertLess(svg.index("Pull Shark"), svg.index("CUSTOM MILESTONES"))
        self.assertIn(">BRONZE TIER<", svg)
        self.assertIn("does not publish tier", svg)
        for threshold in ("1024", "1,024", "128 ", "16 merged"):
            self.assertNotIn(threshold, svg)

    def test_technology_icons_are_local_and_licensed(self):
        icons = json.loads((CONFIG / "icons.json").read_text())
        self.assertIn("CC0", icons["_license"])
        profile = json.loads((CONFIG / "profile.json").read_text())
        for group in profile["stack"]:
            for item in group["items"]:
                self.assertTrue(item.get("icon") in icons["icons"] or item.get("glyph"), item)
        self.assertIn("Simple Icons", self.get("technologies/stack"))

    def test_missing_data_shows_unavailable_not_zero(self):
        m = synthetic_metrics()
        m["achievements"] = {"available": False, "items": []}
        m["languages"] = {"source_repositories": 0, "items": []}
        assets, _ = render_all(m, CONFIG)
        self.assertIn("Unavailable", assets["assets/achievements/achievements-wide-dark.svg"])
        self.assertIn("not enough public source code", assets["assets/analytics/engineering-wide-dark.svg"])

    def test_empty_calendar_renders(self):
        m = synthetic_metrics()
        m["calendar"]["counts"] = [0] * len(m["calendar"]["counts"])
        m["public_activity_by_day"] = {}
        assets, view = render_all(m, CONFIG)
        self.assertEqual(view["total365"], 0)
        self.assertIn("all 0 active days", assets["assets/contributions/snake-narrow-dark.svg"])

    def test_hostile_profile_strings_escaped(self):
        m = synthetic_metrics()
        m["achievements"]["items"][0]["name"] = 'Pull & "Shark" <x>'
        assets, _ = render_all(m, CONFIG)
        self.assertIn("Pull &amp; &quot;Shark&quot; &lt;x&gt;", assets["assets/achievements/achievements-wide-dark.svg"])


class ResponsiveTests(unittest.TestCase):
    def test_layout_choice_keeps_scale_readable(self):
        markup = picture("analytics/overview", "x")
        for viewport, column in MEASURED.items():
            for dark in (False, True):
                src = chosen(markup, viewport, dark)
                layout = re.search(r"-(narrow|medium|wide)-", src).group(1)
                self.assertTrue(src.endswith("-dark.svg" if dark else "-light.svg"), (viewport, src))
                scale = column / LAYOUTS[layout]
                self.assertGreaterEqual(scale, 0.7, (viewport, layout))
                self.assertLessEqual(scale, 1.45, (viewport, layout))
                self.assertGreaterEqual(MIN_TEXT * scale, 10, (viewport, layout))

    def test_reduced_motion_uses_static_calendar(self):
        markup = picture("contributions/snake", "x")
        for viewport in MEASURED:
            for dark in (False, True):
                self.assertIn("contributions/heatmap-", chosen(markup, viewport, dark, reduced=True))
                self.assertIn("contributions/snake-", chosen(markup, viewport, dark, reduced=False))

    def test_media_queries_are_plain(self):
        for queries in MEDIA.values():
            for q in queries:
                self.assertRegex(q, r"^\((min|max)-width: \d+px\)( and \((min|max)-width: \d+px\))?$")


class ReadmeTests(unittest.TestCase):
    def test_readme_references_and_alt_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            written = write_outputs(root, synthetic_metrics(), CONFIG)
            self.assertEqual(len(written), len(ASSETS) * len(LAYOUTS) * 2)
            self.assertEqual(check_readme(root), [])
            self.assertEqual(check_assets(root, THEME, EXTRA), [])
            readme = (root / "README.md").read_text()
            self.assertIn('media="(prefers-color-scheme: dark)"', readme)
            self.assertIn("?tab=achievements", readme)
            self.assertEqual(len(re.findall(r"^## ", readme, re.M)), 8)
            self.assertNotIn("http://", readme.replace("http://www.w3.org", ""))

    def test_unknown_asset_rejected(self):
        with self.assertRaises(UnsafeContent):
            render_readme("{{asset:nope/x|alt}}", render_all(synthetic_metrics(), CONFIG)[1])

    def test_check_readme_flags_missing_and_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text('<img src="assets/x/missing-wide-dark.svg"><img src="https://example.com/x.svg">')
            errors = check_readme(root)
            self.assertTrue(any("missing asset" in e for e in errors))
            self.assertTrue(any("non-local" in e for e in errors))

    def test_committed_readme_is_valid(self):
        self.assertEqual(check_readme(ROOT), [])


if __name__ == "__main__":
    unittest.main()


class ReviewRegressionTests(unittest.TestCase):
    def test_weekday_shares_sum_to_100(self):
        from profilekit.render_contrib import _percentages
        self.assertEqual(sum(_percentages([24, 17, 15, 7, 13, 9, 16])), 100)
        self.assertEqual(sum(_percentages([1, 1, 1])), 100)
        self.assertEqual(_percentages([0, 0]), [0, 0])

    def test_overview_labels_public_counts_all_time_and_pluralises(self):
        m = synthetic_metrics()
        m["public_totals"]["public_repositories"] = 1
        assets, _ = render_all(m, CONFIG)
        svg = assets["assets/analytics/overview-wide-dark.svg"]
        self.assertIn("PUBLIC REPOSITORIES · ALL TIME", svg)
        self.assertIn(">public repository<", svg)

    def test_private_segment_is_neutral(self):
        assets, _ = render_all(synthetic_metrics(), CONFIG)
        for mode in ("dark", "light"):
            svg = assets[f"assets/analytics/engineering-wide-{mode}.svg"]
            self.assertIn(THEME["themes"][mode]["subtle"], svg)

    def test_section_labels_fit_narrow_canvas(self):
        from profilekit.svg import text_width
        assets, _ = render_all(synthetic_metrics(), CONFIG)
        for rel, svg in assets.items():
            if "-narrow-" not in rel:
                continue
            for x, value in re.findall(r'<text x="([0-9.]+)" y="[0-9.]+" class="lb">([^<]+)</text>', svg):
                width = len(value) * 13.5 * 0.66  # mono advance + letter-spacing
                self.assertLessEqual(float(x) + width, LAYOUTS["narrow"] - 20, (rel, value))
