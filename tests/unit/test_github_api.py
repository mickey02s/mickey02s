import socket
import unittest

from tests.helpers import FakeTransport
from profilekit.github_api import ApiError, AuthError, GitHubClient, RateLimitError


def client(responses, **kw):
    transport = FakeTransport(responses)
    sleeps = []
    c = GitHubClient("t0ken-value", transport=transport, sleep=sleeps.append, clock=lambda: 1000.0, **kw)
    return c, transport, sleeps


class RequestTests(unittest.TestCase):
    def test_token_only_sent_to_api_host(self):
        c, t, _ = client([(200, {}, {"ok": 1}), (200, {}, "<html></html>")])
        c.request("GET", "https://api.github.com/user")
        c.fetch_public_html("https://github.com/octo-fixture?tab=achievements")
        self.assertEqual(t.calls[0]["headers"]["Authorization"], "Bearer t0ken-value")
        self.assertNotIn("Authorization", t.calls[1]["headers"])

    def test_refuses_non_github_html(self):
        c, _, _ = client([])
        with self.assertRaises(ApiError):
            c.fetch_public_html("https://example.com/")

    def test_timeout_is_applied(self):
        c, t, _ = client([(200, {}, {})], timeout=7)
        c.request("GET", "https://api.github.com/x")
        self.assertEqual(t.calls[0]["timeout"], 7)

    def test_unauthorized_is_not_retried(self):
        c, t, _ = client([(401, {}, {"message": "Bad credentials"})])
        with self.assertRaises(AuthError) as ctx:
            c.request("GET", "https://api.github.com/user")
        self.assertEqual(len(t.calls), 1)
        self.assertNotIn("t0ken-value", str(ctx.exception))

    def test_forbidden_without_rate_limit_fails_fast(self):
        c, t, _ = client([(403, {"x-ratelimit-remaining": "10"}, {"message": "Resource not accessible"})])
        with self.assertRaises(ApiError):
            c.request("GET", "https://api.github.com/orgs/x")
        self.assertEqual(len(t.calls), 1)

    def test_primary_rate_limit_waits_until_reset(self):
        c, _, sleeps = client([
            (403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1030"}, {"message": "API rate limit exceeded"}),
            (200, {}, {"ok": True}),
        ])
        self.assertEqual(c.request("GET", "https://api.github.com/x"), {"ok": True})
        self.assertEqual(sleeps, [31.0])

    def test_secondary_rate_limit_retry_after(self):
        c, _, sleeps = client([(429, {"retry-after": "5"}, {}), (200, {}, {"ok": 1})])
        c.request("GET", "https://api.github.com/x")
        self.assertEqual(sleeps, [5.0])

    def test_rate_limit_beyond_budget_raises(self):
        c, _, sleeps = client([(403, {"x-ratelimit-remaining": "0", "x-ratelimit-reset": "5000"}, {})], max_wait=60)
        with self.assertRaises(RateLimitError):
            c.request("GET", "https://api.github.com/x")
        self.assertEqual(sleeps, [])

    def test_server_errors_retry_with_bounded_attempts(self):
        c, t, sleeps = client([(502, {}, "bad gateway")] * 3, max_attempts=3)
        with self.assertRaises(ApiError):
            c.request("GET", "https://api.github.com/x")
        self.assertEqual(len(t.calls), 3)
        self.assertEqual(sleeps, [2.0, 4.0])

    def test_network_timeout_then_success(self):
        c, _, sleeps = client([socket.timeout("timed out"), (200, {}, {"v": 1})])
        self.assertEqual(c.request("GET", "https://api.github.com/x"), {"v": 1})
        self.assertEqual(len(sleeps), 1)

    def test_invalid_json(self):
        c, _, _ = client([(200, {}, "not json")])
        with self.assertRaises(ApiError):
            c.request("GET", "https://api.github.com/x")


class GraphQLTests(unittest.TestCase):
    def test_graphql_errors_raise(self):
        c, _, _ = client([(200, {}, {"errors": [{"type": "NOT_FOUND"}], "data": None})])
        with self.assertRaises(ApiError):
            c.graphql("query{x}")

    def test_graphql_rate_limited_error_type(self):
        c, _, _ = client([(200, {}, {"errors": [{"type": "RATE_LIMITED"}]})])
        with self.assertRaises(RateLimitError):
            c.graphql("query{x}")

    def test_pagination_follows_cursor(self):
        page = lambda nodes, nxt: (200, {}, {"data": {"conn": {"nodes": nodes, "pageInfo": {"hasNextPage": bool(nxt), "endCursor": nxt}}}})  # noqa: E731
        c, t, _ = client([page([1, 2], "a"), page([3], "b"), page([4], None)])
        nodes = list(c.graphql_paginate("q", {"login": "x"}, lambda d: d["conn"]))
        self.assertEqual(nodes, [1, 2, 3, 4])
        self.assertEqual([call["body"]["variables"]["cursor"] for call in t.calls], [None, "a", "b"])

    def test_pagination_guard(self):
        page = (200, {}, {"data": {"conn": {"nodes": [], "pageInfo": {"hasNextPage": True, "endCursor": "z"}}}})
        c, _, _ = client([page] * 3)
        with self.assertRaises(ApiError):
            list(c.graphql_paginate("q", {}, lambda d: d["conn"], max_pages=3))

    def test_search_incomplete_results_rejected(self):
        c, _, _ = client([(200, {}, {"total_count": 3, "incomplete_results": True})])
        with self.assertRaises(ApiError):
            c.search_total("author:x is:public")


if __name__ == "__main__":
    unittest.main()
