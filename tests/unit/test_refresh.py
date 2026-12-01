import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import CONFIG, synthetic_metrics
import refresh
from profilekit.github_api import ApiError
from profilekit.publish import publish


def snapshot(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        shutil.copytree(CONFIG, self.root / "config")
        (self.root / "data").mkdir()
        (self.root / "data" / "metrics.json").write_text(json.dumps(synthetic_metrics()))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(refresh.main(["--offline", "--root", str(self.root)]), 0)
        self.before = snapshot(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def quiet(self, fn, *a, **kw):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            code = fn(*a, **kw)
        return code, err.getvalue()

    def test_offline_refresh_is_idempotent(self):
        code, _ = self.quiet(refresh.main, ["--offline", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.root), self.before)

    def test_api_failure_keeps_previous_assets(self):
        def broken(token):
            raise ApiError("HTTP 503", 503)
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "x"}):
            with mock.patch.object(refresh, "collect", side_effect=ApiError("HTTP 503")):
                code, err = self.quiet(refresh.main, ["--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("previous assets kept", err)
        self.assertEqual(snapshot(self.root), self.before)

    def test_missing_token_fails_cleanly(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            code, err = self.quiet(refresh.main, ["--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertEqual(snapshot(self.root), self.before)

    def test_validation_failure_keeps_previous_assets(self):
        with mock.patch.object(refresh, "validate_repository", return_value=["forced failure"]):
            code, err = self.quiet(refresh.main, ["--offline", "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("forced failure", err)
        self.assertEqual(snapshot(self.root), self.before)

    def test_corrupt_metrics_keeps_previous_assets(self):
        bad = synthetic_metrics()
        del bad["calendar"]
        (self.root / "data" / "metrics.json").write_text(json.dumps(bad))
        expected = snapshot(self.root)
        code, _ = self.quiet(refresh.main, ["--offline", "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertEqual(snapshot(self.root), expected)
        self.assertFalse((self.root / ".refresh-staging").exists())


class PublishTests(unittest.TestCase):
    def test_failure_mid_swap_restores_previous(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, staging = Path(tmp) / "root", Path(tmp) / "staging"
            for base, tag in ((root, "old"), (staging, "new")):
                (base / "assets").mkdir(parents=True)
                (base / "assets" / "a.svg").write_text(tag)
                (base / "data").mkdir()
                (base / "data" / "m.json").write_text(tag)
                (base / "README.md").write_text(tag)
            calls = []

            def flaky(src, dst):
                calls.append((src, dst))
                if src == staging / "data":
                    raise OSError("disk full")
                os.replace(src, dst)

            with self.assertRaises(OSError):
                publish(staging, root, replace=flaky)
            self.assertEqual((root / "assets" / "a.svg").read_text(), "old")
            self.assertEqual((root / "data" / "m.json").read_text(), "old")
            self.assertEqual((root / "README.md").read_text(), "old")
            self.assertFalse((root / ".refresh-backup").exists())

    def test_missing_staging_item_aborts_before_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, staging = Path(tmp) / "root", Path(tmp) / "staging"
            root.mkdir()
            staging.mkdir()
            (root / "README.md").write_text("old")
            with self.assertRaises(FileNotFoundError):
                publish(staging, root)
            self.assertEqual((root / "README.md").read_text(), "old")


if __name__ == "__main__":
    unittest.main()
