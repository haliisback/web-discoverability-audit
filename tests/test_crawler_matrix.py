import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from audit import main
from crawler_matrix import policy_matrix, render_matrix

ORIGIN = "https://example.org"
BEFORE = "User-agent: *\nAllow: /"
AFTER = "User-agent: GPTBot\nDisallow: /private\n\nUser-agent: *\nAllow: /"
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class MatrixTests(unittest.TestCase):
    def test_access_changes(self):
        result = policy_matrix(ORIGIN, ["/", "/private"], AFTER, BEFORE)
        self.assertEqual(result["changes"], 1)
        self.assertEqual(result["rows"][1]["changed"], {"GPTBot": {"before": True, "after": False}})
        self.assertTrue(result["rows"][1]["access"]["OAI-SearchBot"])

    def test_invalid_inputs(self):
        for origin, paths in [(ORIGIN + "/docs", ["/"]), (ORIGIN, []), (ORIGIN, ["/"] * 101),
                              (ORIGIN, ["//other.org"]), (ORIGIN, ["/?x"]), (ORIGIN, ["/", "/"]),
                              ("https://user@example.org", ["/"])]:
            with self.subTest(origin=origin, paths=paths), self.assertRaises(ValueError):
                policy_matrix(origin, paths, AFTER)

    def test_html_escapes_input(self):
        data = policy_matrix(ORIGIN, ["/<script>"], AFTER)
        result = render_matrix(data)
        self.assertIn("/&lt;script&gt;", result)
        self.assertNotIn("<script>", result)

    @patch("audit.fetch")
    def test_cli_is_offline(self, fetch):
        out = io.StringIO()
        with patch("sys.argv", ["audit.py", ORIGIN, "--crawler-matrix", "--local-file",
                                str(EXAMPLES / "robots.txt"), "--path", "/private"]), contextlib.redirect_stdout(out):
            self.assertEqual(main(), 0)
        self.assertFalse(json.loads(out.getvalue())["rows"][0]["access"]["GPTBot"])
        fetch.assert_not_called()

    @patch("audit.fetch")
    def test_cli_deep_is_offline_and_opt_in(self, fetch):
        for flag in ([], ["--deep"]):
            out = io.StringIO()
            with patch("sys.argv", ["audit.py", ORIGIN + "/docs", "--local-file",
                                    str(EXAMPLES / "before.html"), *flag]), contextlib.redirect_stdout(out):
                self.assertEqual(main(), 0)
            self.assertEqual("deep_checks" in json.loads(out.getvalue()), bool(flag))
        fetch.assert_not_called()
