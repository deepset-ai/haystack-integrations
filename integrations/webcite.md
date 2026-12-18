---
layout: integration
name: Webcite
description: Verify claims against sources, search with passage links, and convert PDFs and office files to Markdown
authors:
  - name: StrategyConnect
    socials:
      github: strategyconnect
pypi: https://pypi.org/project/webcite-haystack/
repo: https://github.com/strategyconnect/webcite-haystack
report_issue: https://github.com/strategyconnect/webcite-haystack/issues
type: Search & Extraction
toc: true
logo: /logos/webcite.png
version: Haystack 2.0
---

### Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

[Webcite](https://webcite.co) checks claims against sources and binds each citation to the passage it quotes.

**Free plan:** $0 with 100 credits, renewing every 30 days while credits remain: enough for 25 claim verifications. No paid plan is needed to try this integration.

This integration provides three components:

- `WebciteClaimVerifier`: a verdict per claim, with the citations it rests on as `Document`s. Each document's content is the source passage; `meta` holds the stance, URL, title and, when available, a `deep_link` that opens the page at that passage.
- `WebciteWebSearch`: sources for a query as `Document`s plus `links`, with the passage as content when the page was read.
- `WebciteDocumentConverter`: PDFs, scans, images, spreadsheets and office files to Markdown `Document`s.

You need a Webcite API key, created at [webcite.co/api-keys](https://webcite.co/api-keys). A verification costs 4 credits and a search 2.

## Installation

```bash
pip install webcite-haystack
export WEBCITE_API_KEY=...
```

Works with Haystack 2.9 or newer, including Haystack 3.x (webcite-haystack 0.1.4 or newer).

## Usage

```python
from haystack_integrations.components.verifiers.webcite import WebciteClaimVerifier

verifier = WebciteClaimVerifier(max_citations=2)
out = verifier.run(claims=["The Great Wall of China is visible from the Moon with the naked eye."])
print(out["verdicts"][0]["result"])
for doc in out["documents"]:
    print(doc.meta["stance"], doc.meta["url"])
```

Recorded output ([webcite.co/samples/claim-great-wall.json](https://webcite.co/samples/claim-great-wall.json)):

```text
contradicted
contradicts https://www.nasa.gov/image-article/great-wall/
inconclusive https://www.britannica.com/question/Can-you-see-the-Great-Wall-of-China-from-space
```

A full pipeline (convert a PDF, search, verify) is in the package's [example](https://github.com/strategyconnect/webcite-haystack/blob/main/examples/pipeline.py), and a walkthrough is at [webcite.co/integrations/haystack](https://webcite.co/integrations/haystack).

## License

`webcite-haystack` is distributed under the terms of the MIT license.

