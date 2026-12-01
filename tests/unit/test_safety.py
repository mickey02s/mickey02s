import unittest
from pathlib import Path

from tests.helpers import ROOT
from profilekit.safety import (UnsafeContent, safe_color, safe_label, safe_output_path, scan_denylist,
                               scan_secrets, validate_svg)
from profilekit.svg import document, esc, text

OK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" role="img"><title>t</title>%s</svg>'


class EscapingTests(unittest.TestCase):
    def test_xml_escaping(self):
        self.assertEqual(esc('<a href="x">&\'</a>'), "&lt;a href=&quot;x&quot;&gt;&amp;&#39;&lt;/a&gt;")

    def test_control_characters_removed(self):
        self.assertEqual(esc("a\x00b\x1fc"), "abc")

    def test_hostile_text_renders_as_text(self):
        svg = document(10, 10, "<script>", "x&y", [text(0, 0, "</text><script>alert(1)</script>")])
        root = validate_svg(svg)
        self.assertNotIn("<script>", svg)
        self.assertEqual(root.find("{http://www.w3.org/2000/svg}title").text, "<script>")


class SvgRejectionTests(unittest.TestCase):
    def assertRejected(self, body, raw=None):
        with self.assertRaises(UnsafeContent):
            validate_svg(raw if raw is not None else OK % body)

    def test_accepts_minimal(self):
        validate_svg(OK % '<rect width="1" height="1" fill="url(#g)"/>')

    def test_rejects_script(self):
        self.assertRejected("<script>alert(1)</script>")

    def test_rejects_foreign_object_and_image(self):
        self.assertRejected("<foreignObject/>")
        self.assertRejected('<image href="https://example.com/x.png"/>')

    def test_rejects_event_handlers(self):
        self.assertRejected('<rect onload="alert(1)"/>')
        self.assertRejected('<rect ONCLICK="x"/>')

    def test_rejects_external_references(self):
        self.assertRejected('<use href="https://example.com/a.svg#x"/>')
        self.assertRejected('<rect fill="url(https://example.com/x)"/>')
        self.assertRejected('<style>@import url(https://example.com/a.css);</style>')
        self.assertRejected('<rect style="fill:url(http://x)"/>')
        self.assertRejected('<a xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="javascript:alert(1)"/>')

    def test_rejects_data_and_javascript_uris(self):
        self.assertRejected('<rect fill="data:image/png;base64,AA"/>')

    def test_rejects_entities_and_doctype(self):
        xxe = '<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]>' + OK % "<text>&x;</text>"
        self.assertRejected(None, xxe)

    def test_rejects_cdata_and_malformed(self):
        self.assertRejected("<style><![CDATA[a{}]]></style>")
        self.assertRejected(None, "<svg")

    def test_requires_title_and_namespace(self):
        self.assertRejected(None, '<svg viewBox="0 0 1 1" role="img"><title>t</title></svg>')
        self.assertRejected(None, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1" role="img"></svg>')


class InputSanitisationTests(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(safe_label("C++"), "C++")
        self.assertEqual(safe_label("Jupyter Notebook"), "Jupyter Notebook")
        self.assertIsNone(safe_label("<b>x</b>"))
        self.assertIsNone(safe_label("x" * 80))
        self.assertIsNone(safe_label(None))

    def test_colors(self):
        self.assertEqual(safe_color("#a1b2c3", "#000000"), "#A1B2C3")
        self.assertEqual(safe_color("red;background:url(x)", "#000000"), "#000000")


class PathTests(unittest.TestCase):
    def test_valid_path(self):
        p = safe_output_path(ROOT, "assets/contributions/heatmap-narrow-dark.svg")
        self.assertTrue(str(p).startswith(str((ROOT / "assets").resolve())))

    def test_traversal_and_unexpected_names_rejected(self):
        for bad in ("assets/../README.md", "../assets/x/y-wide-dark.svg", "/etc/passwd", "assets/x/y.svg",
                    "assets/x/../../y-wide-dark.svg", "assets/x/Y-wide-dark.svg", "assets/x/y-dark.svg",
                    "assets/x/y-huge-dark.svg"):
            with self.assertRaises(UnsafeContent, msg=bad):
                safe_output_path(ROOT, bad)


class ScannerTests(unittest.TestCase):
    def test_secret_patterns(self):
        self.assertTrue(scan_secrets("token: ghp_" + "a" * 36))
        self.assertTrue(scan_secrets("github_pat_" + "A" * 50))
        self.assertFalse(scan_secrets("ghp_short"))

    def test_denylist_case_insensitive(self):
        self.assertEqual(scan_denylist("Internal-Project here", ["internal-project", "other"]), ["internal-project"])

    def test_fixtures_contain_no_real_identifiers(self):
        blob = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "tests" / "fixtures").iterdir() if p.is_file())
        self.assertNotIn("mickey02s", blob)
        self.assertNotIn("Innovio", blob)
        self.assertFalse(scan_secrets(blob))
        denylist = ROOT / ".privacy-denylist"
        if denylist.exists():
            terms = [t.strip() for t in denylist.read_text().splitlines() if t.strip() and not t.startswith("#")]
            self.assertEqual(scan_denylist(blob, terms), [])


if __name__ == "__main__":
    unittest.main()
