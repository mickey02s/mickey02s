import copy
import datetime as dt
import json
import unittest

from tests.helpers import FIXTURES, FakeClient, load_fixture
from profilekit.collector import collect, parse_achievement_detail, parse_achievements
from profilekit.github_api import ApiError
from profilekit.safety import UnsafeContent

PRIVACY = {"publish_restricted_contribution_counts": True, "exclude_language_repositories": ["octo-fixture"],
           "max_listed_open_source_repositories": 6, "fetch_public_achievements": True}
AS_OF = dt.date(2024, 3, 1)


def run(privacy=PRIVACY, fixture=None, **kw):
    html = (FIXTURES / "achievements.html").read_text()
    client = FakeClient(fixture or load_fixture("graphql.json"), html, **kw)
    return collect(client, "octo-fixture", AS_OF, privacy), client


class CollectorTests(unittest.TestCase):
    def test_calendar_parsing_and_date_boundary(self):
        m, _ = run()
        self.assertEqual(m["calendar"]["start"], "2023-01-01")
        counts = m["calendar"]["counts"]
        self.assertEqual(len(counts), (AS_OF - dt.date(2023, 1, 1)).days + 1)
        self.assertEqual(sum(counts), 3 + 4 + 5 + 3)  # 2024-03-02 is after as_of and excluded
        self.assertEqual(counts[-2:], [5, 3])  # Feb 29 and Mar 1 (leap year)

    def test_private_repositories_are_filtered_everywhere(self):
        m, _ = run()
        blob = json.dumps(m)
        for leaked in ("secret-org", "private-thing", "hidden", "Rust"):
            self.assertNotIn(leaked, blob)
        self.assertEqual(m["public_totals"]["public_repositories"], 3)
        self.assertEqual(m["public_totals"]["stars"], 1 + 4 + 2)
        days = m["public_activity_by_day"]
        self.assertEqual(days["2024-03-01"], {"merged": 0, "pull_requests": 1, "reviews": 1})
        self.assertNotIn("issues", json.dumps(days))  # only issue was private
        self.assertEqual(days["2024-02-28"] if "2024-02-28" in days else {}, {})  # private commits dropped

    def test_typed_pagination_followed(self):
        m, client = run()
        cursors = [v.get("cursor") for q, v in client.queries if v and "pullRequestContributions" in q]
        self.assertIn("c1", cursors)
        self.assertEqual(m["public_activity_by_day"]["2024-02-29"], {"commits": 1, "merged": 1, "pull_requests": 1})

    def test_utc_day_normalisation(self):
        m, _ = run()
        self.assertIn("2023-12-31", m["public_activity_by_day"])

    def test_languages_exclude_profile_fork_private_and_unsafe(self):
        m, _ = run()
        self.assertEqual(m["languages"]["source_repositories"], 1)
        self.assertEqual([i["name"] for i in m["languages"]["items"]], ["Go"])
        self.assertEqual(m["languages"]["items"][0]["color"], "#00ADD8")

    def test_open_source_list_sanitised(self):
        m, _ = run()
        self.assertEqual(m["open_source_repositories"], ["example-org/example-lib"])

    def test_search_queries_are_public_only(self):
        m, client = run()
        searches = [q for q, v in client.queries if v is None]
        self.assertEqual(len(searches), 4)
        self.assertTrue(all("is:public" in q for q in searches))
        self.assertEqual(m["public_totals"]["pull_requests_reviewed"], 4)

    def test_achievements_parsed_and_sanitised(self):
        m, _ = run()
        self.assertEqual(m["achievements"]["items"], [
            {"slug": "pull-shark", "name": "Pull Shark", "tier": 3, "tier_color": "silver"},
            {"slug": "yolo", "name": "YOLO", "tier": 1, "tier_color": "default"},
        ])

    def test_achievement_detail_parsed_from_social_metadata(self):
        html = ('<meta property="og:image" content="https://github.githubassets.com/assets/pull-shark-gold-0123abcd.png" />'
                '<meta name="twitter:description" content="@octo-fixture opened pull requests that have been merged." />')
        self.assertEqual(parse_achievement_detail(html, "octo-fixture", "pull-shark"),
                         {"description": "Opened pull requests that have been merged.", "tier_name": "gold"})
        tagline = '<meta name="twitter:description" content="You want it? You merge it." />'
        self.assertEqual(parse_achievement_detail(tagline, "octo-fixture", "yolo"), {"description": "You want it? You merge it."})

    def test_achievement_detail_rejects_unsafe_or_mismatched(self):
        html = ('<meta property="og:image" content="https://github.githubassets.com/assets/yolo-gold-0123.png" />'
                '<meta name="twitter:description" content="<script>alert(1)</script>" />')
        self.assertEqual(parse_achievement_detail(html, "octo-fixture", "pull-shark"), {})

    def test_achievements_failure_is_marked_unavailable(self):
        m, _ = run(fail_achievements=True)
        self.assertEqual(m["achievements"], {"available": False, "items": []})
        self.assertEqual(parse_achievements("<html>changed layout</html>"), [])

    def test_restricted_counts_can_be_withheld(self):
        m, _ = run(privacy=dict(PRIVACY, publish_restricted_contribution_counts=False))
        self.assertEqual(sum(m["calendar"]["counts"]), 2 + 1 + 1 + 1 + 1)  # public typed contributions only
        self.assertFalse(m["privacy"]["restricted_counts_published"])

    def test_missing_user_raises(self):
        fx = load_fixture("graphql.json")
        fx["profile"] = {"user": None}
        with self.assertRaises(ApiError):
            run(fixture=fx)

    def test_invalid_login_rejected(self):
        with self.assertRaises(UnsafeContent):
            collect(FakeClient(load_fixture("graphql.json")), "bad login;rm -rf", AS_OF, PRIVACY)

    def test_negative_counts_rejected(self):
        fx = copy.deepcopy(load_fixture("graphql.json"))
        fx["calendar"]["2024"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][0]["contributionDays"][0]["contributionCount"] = -3
        with self.assertRaises(UnsafeContent):
            run(fixture=fx)

    def test_empty_repositories(self):
        fx = load_fixture("graphql.json")
        fx["repos"] = {"first": {"user": {"repositories": {"totalCount": 0, "pageInfo": {"hasNextPage": False}, "nodes": []}}}}
        m, _ = run(fixture=fx)
        self.assertEqual(m["languages"], {"source_repositories": 0, "items": []})
        self.assertEqual(m["public_totals"]["stars"], 0)


if __name__ == "__main__":
    unittest.main()
