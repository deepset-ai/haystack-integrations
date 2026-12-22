#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2022-present deepset GmbH <info@deepset.ai>
#
# SPDX-License-Identifier: Apache-2.0

"""
Write the monthly PyPI installs of each Haystack integration to one JSON file.

Reads the PyPI package from each integration page's `pypi:` front-matter
field and asks the pypistats API for its downloads over the last month. The
numbers include mirrors and CI runs, so they are "monthly installs", not a
count of users.

A package that several pages share belongs to the page named after it
(`vllm` for `vllm-haystack`, `mcp` for `mcp-haystack`), which gets the number.
The other pages name it because they have no package of their own, so they
are flagged as sharing it and get no number. A shared package that no page is
named after, such as `haystack-ai`, gives no page a number.
Pages without a `pypi:` field get no number either, and sort last on the site.

If pypistats can't be reached for a package, the value from the previous run
is kept, so one failed request doesn't drop an integration from the sort.
"""

from __future__ import annotations

import argparse
import datetime
import json
import logging
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Callable
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

PYPISTATS_URL = "https://pypistats.org/api/packages/{package}/recent?period=month"
USER_AGENT = "haystack-integrations-monthly-installs (+https://github.com/deepset-ai/haystack-integrations)"

_FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_PYPI_RE = re.compile(r"^pypi:\s*(\S+)\s*$", re.MULTILINE)
_PACKAGE_RE = re.compile(r"^https?://pypi\.org/project/([A-Za-z0-9._-]+)/?$")


def normalize(package: str) -> str:
    """Return the PEP 503 normalized form of a package name."""
    return re.sub(r"[-_.]+", "-", package).lower()


def pypi_package(page_text: str) -> str | None:
    """Return the normalized PyPI package an integration page names, if any."""
    front_matter = _FRONT_MATTER_RE.match(page_text)
    if not front_matter:
        return None
    field = _PYPI_RE.search(front_matter.group(1))
    if not field:
        return None
    url = field.group(1).strip("'\"")
    match = _PACKAGE_RE.match(url)
    return normalize(match.group(1)) if match else None


def read_pages(integrations_dir: Path) -> dict[str, str | None]:
    """Map each integration page's slug to the PyPI package it names (or None)."""
    return {
        page.stem: pypi_package(page.read_text(encoding="utf-8"))
        for page in sorted(integrations_dir.glob("*.md"))
    }


def fetch_last_month(package: str, attempts: int = 4) -> int | None:
    """Return the package's downloads over the last month, or None if pypistats fails."""
    request = urllib.request.Request(
        PYPISTATS_URL.format(package=package), headers={"User-Agent": USER_AGENT}
    )
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                return int(json.load(response)["data"]["last_month"])
        except urllib.error.HTTPError as error:
            if error.code == 404:
                logger.warning("pypistats has no data for %s", package)
                return None
            if error.code != 429 or attempt == attempts:
                logger.warning("pypistats answered %s for %s", error.code, package)
                return None
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as error:
            if attempt == attempts:
                logger.warning("could not read pypistats for %s: %s", package, error)
                return None
        time.sleep(15 * attempt)  # rate limited or a transient error: back off and retry
    return None


def owns(slug: str, package: str) -> bool:
    """Report whether a page is the one a package is named after."""
    name = normalize(slug)
    return package in (name, f"{name}-haystack")


def build(
    pages: dict[str, str | None],
    previous: dict[str, dict],
    fetch: Callable[[str], int | None],
    today: datetime.date,
) -> dict:
    """Build the JSON document from the pages, the previous run and a fetch function."""
    uses = Counter(package for package in pages.values() if package)
    counts: dict[str, int | None] = {}
    integrations: dict[str, dict] = {}
    for slug, package in pages.items():
        entry: dict = {"pypi": package, "monthly_installs": None}
        if package is None:
            pass
        elif uses[package] > 1 and not owns(slug, package):
            entry["shared_package"] = True
        else:
            if package not in counts:
                counts[package] = fetch(package)
            installs = counts[package]
            if installs is None and previous.get(slug, {}).get("pypi") == package:
                installs = previous[slug].get("monthly_installs")
            entry["monthly_installs"] = installs
        integrations[slug] = entry
    return {
        "updated": today.isoformat(),
        "source": "pypistats.org, downloads over the last month (includes mirrors and CI)",
        "integrations": integrations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--integrations-dir", type=Path, default=Path("integrations"))
    parser.add_argument("--output", type=Path, default=Path("integrations-monthly-installs.json"))
    parser.add_argument(
        "--delay", type=float, default=2.0, help="seconds between pypistats requests"
    )
    args = parser.parse_args(argv)

    pages = read_pages(args.integrations_dir)
    if not pages:
        logger.error("no integration pages in %s", args.integrations_dir)
        return 1
    previous: dict[str, dict] = {}
    if args.output.exists():
        previous = json.loads(args.output.read_text(encoding="utf-8")).get("integrations", {})

    def paced_fetch(package: str) -> int | None:
        time.sleep(args.delay)
        return fetch_last_month(package)

    document = build(pages, previous, paced_fetch, datetime.datetime.now(datetime.UTC).date())
    args.output.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    counted = sum(1 for e in document["integrations"].values() if e["monthly_installs"] is not None)
    logger.info("wrote %s: %d of %d integrations have a number", args.output, counted, len(pages))
    return 0


if __name__ == "__main__":
    sys.exit(main())
