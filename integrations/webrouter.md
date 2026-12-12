---
layout: integration
name: WebRouter
description: Web search and page extraction for Haystack, with no API key required by default
authors:
    - name: deepset
      socials:
        github: deepset-ai
pypi: https://pypi.org/project/webrouter-haystack/
repo: https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/webrouter
type: Search & Extraction
report_issue: https://github.com/deepset-ai/haystack-core-integrations/issues
logo: /logos/webrouter.svg
version: Haystack 3.0
toc: true
enterprise: true
---

### Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [Credentials](#credentials)
- [License](#license)

## Overview

[WebRouter](https://github.com/Nimbleway/webrouter) puts one typed interface in front of several web search and page extraction providers. The `webrouter-haystack` integration provides two Haystack components:

- `WebRouterWebSearch` returns search results as `documents` and source URLs as `links`.
- `WebRouterFetcher` retrieves content from URLs as `documents`, with the serving provider and failed URLs in its request-level `meta` output.

Both components support sync and native async execution. By default, they use providers that need no API key and fall back when a provider fails. Search content can be a snippet or a full page, depending on the backend; use the fetcher when you need content from the source URLs.

See the [component API reference](https://docs.haystack.deepset.ai/reference/integrations-webrouter) and [WebRouter documentation](https://docs.webrouter.net/) for supported providers and options.

## Installation

Use Python 3.11 or later with Haystack 3:

```bash
pip install webrouter-haystack
```

## Usage

The following search-to-fetch pipeline needs no API key:

```python
from haystack import Pipeline
from haystack_integrations.components.fetchers.webrouter import WebRouterFetcher
from haystack_integrations.components.websearch.webrouter import WebRouterWebSearch

search = WebRouterWebSearch(top_k=1)
fetcher = WebRouterFetcher()
pipeline = Pipeline()
pipeline.add_component("search", search)
pipeline.add_component("fetcher", fetcher)
pipeline.connect("search.links", "fetcher.urls")

try:
    result = pipeline.run(data={"search": {"query": "What is Haystack by deepset?"}})
    for document in result["fetcher"]["documents"]:
        print(document.content)
    print(result["fetcher"]["meta"]["failures"])
finally:
    search.close()
    fetcher.close()
```

The fetcher returns successful documents when some URLs fail and lists failures under `meta["failures"]`. It raises `web_router.WebRouterError` if no page can be fetched. `content_format` selects Markdown, HTML or text where the backend supports it; a `format` entry in `extract_params` takes precedence.

For asynchronous execution, use `run_async()` and release clients with `await close_async()`.

## Credentials

Both components disable automatic environment credential discovery with `use_environment=False`. For a keyed provider, explicitly select a Haystack Secret through `provider_keys`:

```python
from haystack.utils import Secret
from haystack_integrations.components.websearch.webrouter import WebRouterWebSearch

search = WebRouterWebSearch(
    provider="tavily",
    provider_keys={"tavily": Secret.from_env_var("TAVILY_API_KEY")},
)
```

Only the named Secrets resolve during warm-up. This mapping supports API-key-only configuration; providers needing additional constructor credentials or endpoint settings are not exposed. The component API reference lists supported configurations. The same mapping is available on `WebRouterFetcher`.

## License

`webrouter-haystack` and WebRouter are distributed under the [Apache-2.0 license](https://spdx.org/licenses/Apache-2.0.html).
