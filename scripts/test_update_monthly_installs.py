# SPDX-FileCopyrightText: 2022-present deepset GmbH <info@deepset.ai>
#
# SPDX-License-Identifier: Apache-2.0

"""Tests for update_monthly_installs.py. Run with: python -m unittest discover scripts"""

from __future__ import annotations

import datetime
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))

import update_monthly_installs as umi  # noqa: E402

TODAY = datetime.date(2026, 12, 22)


def page(pypi: str | None) -> str:
    field = f"pypi: {pypi}\n" if pypi else ""
    return f"---\nlayout: integration\nname: X\n{field}type: Tool Integration\n---\n\nBody pypi: https://pypi.org/project/not-this/\n"


class PypiPackageTest(unittest.TestCase):
    def test_reads_the_front_matter_field(self):
        self.assertEqual(umi.pypi_package(page("https://pypi.org/project/a2a-haystack")), "a2a-haystack")
        self.assertEqual(umi.pypi_package(page("https://pypi.org/project/Foo_Bar.haystack/")), "foo-bar-haystack")

    def test_ignores_the_body_and_missing_or_odd_fields(self):
        self.assertIsNone(umi.pypi_package(page(None)))
        self.assertIsNone(umi.pypi_package(page("https://github.com/example/repo")))
        self.assertIsNone(umi.pypi_package("no front matter\npypi: https://pypi.org/project/x/\n"))


class BuildTest(unittest.TestCase):
    def test_counts_own_packages_and_flags_shared_ones(self):
        pages = {
            "a2a": "a2a-haystack",
            "core-one": "haystack-ai",
            "core-two": "haystack-ai",
            "no-package": None,
        }
        fetch = mock.Mock(return_value=1200)
        doc = umi.build(pages, {}, fetch, TODAY)
        fetch.assert_called_once_with("a2a-haystack")
        self.assertEqual(doc["updated"], "2026-12-22")
        self.assertEqual(doc["integrations"]["a2a"], {"pypi": "a2a-haystack", "monthly_installs": 1200})
        self.assertEqual(
            doc["integrations"]["core-one"],
            {"pypi": "haystack-ai", "monthly_installs": None, "shared_package": True},
        )
        self.assertEqual(doc["integrations"]["no-package"], {"pypi": None, "monthly_installs": None})
        self.assertIn("includes mirrors and CI", doc["source"])

    def test_a_shared_package_counts_only_for_the_page_named_after_it(self):
        pages = {"vllm": "vllm-haystack", "kolibri": "vllm-haystack", "mcp": "mcp-haystack", "tendem": "mcp-haystack"}
        fetch = mock.Mock(side_effect=lambda p: {"vllm-haystack": 40, "mcp-haystack": 70}[p])
        doc = umi.build(pages, {}, fetch, TODAY)
        self.assertEqual(doc["integrations"]["vllm"], {"pypi": "vllm-haystack", "monthly_installs": 40})
        self.assertEqual(doc["integrations"]["mcp"], {"pypi": "mcp-haystack", "monthly_installs": 70})
        for borrower in ("kolibri", "tendem"):
            self.assertTrue(doc["integrations"][borrower]["shared_package"])
            self.assertIsNone(doc["integrations"][borrower]["monthly_installs"])
        self.assertEqual(fetch.call_count, 2)

    def test_keeps_the_previous_number_when_pypistats_fails(self):
        previous = {"a2a": {"pypi": "a2a-haystack", "monthly_installs": 900}}
        doc = umi.build({"a2a": "a2a-haystack"}, previous, lambda _p: None, TODAY)
        self.assertEqual(doc["integrations"]["a2a"]["monthly_installs"], 900)

    def test_does_not_carry_a_number_over_to_a_new_package(self):
        previous = {"a2a": {"pypi": "old-package", "monthly_installs": 900}}
        doc = umi.build({"a2a": "a2a-haystack"}, previous, lambda _p: None, TODAY)
        self.assertIsNone(doc["integrations"]["a2a"]["monthly_installs"])


class FetchTest(unittest.TestCase):
    def response(self, body: dict):
        cm = mock.MagicMock()
        cm.__enter__.return_value = mock.Mock(read=lambda *a: json.dumps(body).encode())
        return cm

    def test_reads_last_month(self):
        with mock.patch.object(umi.urllib.request, "urlopen", return_value=self.response({"data": {"last_month": 42}})):
            self.assertEqual(umi.fetch_last_month("a2a-haystack"), 42)

    def test_retries_a_rate_limit_then_gives_up(self):
        error = umi.urllib.error.HTTPError("u", 429, "Too Many Requests", {}, None)
        with mock.patch.object(umi.urllib.request, "urlopen", side_effect=error) as urlopen, mock.patch.object(
            umi.time, "sleep"
        ):
            self.assertIsNone(umi.fetch_last_month("a2a-haystack", attempts=3))
        self.assertEqual(urlopen.call_count, 3)

    def test_a_missing_package_is_not_retried(self):
        error = umi.urllib.error.HTTPError("u", 404, "Not Found", {}, None)
        with mock.patch.object(umi.urllib.request, "urlopen", side_effect=error) as urlopen:
            self.assertIsNone(umi.fetch_last_month("nope"))
        self.assertEqual(urlopen.call_count, 1)


class MainTest(unittest.TestCase):
    def test_writes_sorted_json_and_keeps_old_values_on_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "integrations").mkdir()
            (root / "integrations" / "b.md").write_text(page("https://pypi.org/project/b-haystack/"))
            (root / "integrations" / "a.md").write_text(page("https://pypi.org/project/a-haystack/"))
            out = root / "out.json"
            out.write_text(json.dumps({"integrations": {"b": {"pypi": "b-haystack", "monthly_installs": 7}}}))
            with mock.patch.object(umi, "fetch_last_month", side_effect=lambda p: 5 if p == "a-haystack" else None):
                self.assertEqual(
                    umi.main(["--integrations-dir", str(root / "integrations"), "--output", str(out), "--delay", "0"]),
                    0,
                )
            doc = json.loads(out.read_text())
            self.assertEqual(list(doc["integrations"]), ["a", "b"])
            self.assertEqual(doc["integrations"]["a"]["monthly_installs"], 5)
            self.assertEqual(doc["integrations"]["b"]["monthly_installs"], 7)


if __name__ == "__main__":
    unittest.main()
