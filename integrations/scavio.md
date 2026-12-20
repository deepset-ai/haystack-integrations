---
layout: integration
name: Scavio
description: Give Haystack agents every Scavio endpoint (2,400+ on 337 platforms) and web search as Documents
authors:
    - name: Scavio
      socials:
        github: scavio-ai
repo: https://github.com/scavio-ai/haystack-scavio
pypi: https://pypi.org/project/scavio-haystack
type: Search & Extraction
report_issue: https://github.com/scavio-ai/haystack-scavio/issues
logo: /logos/scavio.png
version: Haystack 2.0
toc: true
---

### Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
  - [ScavioWebSearch](#scaviowebsearch)
  - [Parameters](#parameters)
- [Every endpoint: ScavioToolset](#every-endpoint-scaviotoolset)
- [License](#license)

## Overview

[Scavio](https://scavio.dev) is a real-time data API built for AI agents. One key reaches 2,400+
live endpoints on 337 platforms -- search engines, marketplaces, retailers, social networks,
real-estate portals, job boards, app stores and ad libraries -- plus an extract endpoint that
turns any URL into HTML, Markdown or plain text. Everything comes back as structured JSON, with
no scraping or proxies to run.

This integration ships two things:

- `ScavioToolset`: a Haystack `Toolset` that gives an `Agent` every Scavio endpoint, either as
  three tools that search, describe and call any endpoint, or as one tool per endpoint of the
  platforms you name. See [Every endpoint](#every-endpoint-scaviotoolset).
- `ScavioWebSearch`: searches the web using Scavio's Google web search endpoint and returns
  results as Haystack `Document` objects along with source URLs, a drop-in peer of Haystack's
  other web-search components.

You need a Scavio API key to use this integration. You can get one at
[dashboard.scavio.dev](https://dashboard.scavio.dev/sign-up).

## Installation

```bash
pip install scavio-haystack
```

## Usage

### ScavioWebSearch

`ScavioWebSearch` queries the Scavio search API and returns results as Haystack `Document` objects
containing the content snippets and metadata (title, URL). Source URLs are also returned separately.

Set your API key as the `SCAVIO_API_KEY` environment variable.

#### Basic Example

```python
from haystack_integrations.components.websearch.scavio import ScavioWebSearch

web_search = ScavioWebSearch(top_k=5)

result = web_search.run(query="What is Haystack by deepset?")
documents = result["documents"]
links = result["links"]
```

#### Async Support

The component supports asynchronous execution via `run_async`:

```python
import asyncio
from haystack_integrations.components.websearch.scavio import ScavioWebSearch

async def main():
    web_search = ScavioWebSearch(top_k=3)
    result = await web_search.run_async(query="What is Haystack by deepset?")
    print(f"Found {len(result['documents'])} documents")

asyncio.run(main())
```

### Parameters

The component takes three arguments:

- **`api_key`**: API key for Scavio. Defaults to the `SCAVIO_API_KEY` environment variable.
- **`top_k`**: Maximum number of results to return. Defaults to 10.
- **`search_params`**: Additional parameters forwarded to the Scavio Google search endpoint. Set
  them once on the constructor, or pass `search_params` to `run` / `run_async` to replace them for
  a single call.

#### `search_params` keys

| Key | Description |
| --- | --- |
| `gl` | Country of the search, ISO 3166-1 alpha-2 (e.g. `us`). |
| `hl` | UI language, ISO 639-1 (e.g. `en`). |
| `start` | Result **offset**, not a page number: `0` is the first page, `10` the second, and so on up to `990`. |
| `google_domain` | Regional Google domain (e.g. `google.co.uk`). |
| `location` | Canonical location name; encoded to a UULE string for you. |
| `uule` | Pre-encoded UULE location string. Takes priority over `location`. |
| `device` | `desktop` or `mobile`. |
| `lr` | Language restrict (e.g. `lang_en`). |
| `cr` | Country restrict (e.g. `countryUS`). |
| `safe` | Set to `active` to enable SafeSearch. |
| `nfpr` | `True` disables spelling correction and auto-fixes. |
| `filter` | `"0"` disables the omitted / similar-results filter. |
| `time_period` | One of `last_hour`, `last_day`, `last_week`, `last_month`, `last_year`. |
| `resolve_ai_overview` | Resolve a deferred AI Overview. Enabled server-side by default. |

```python
web_search = ScavioWebSearch(
    top_k=5,
    search_params={"gl": "de", "hl": "de", "time_period": "last_week"},
)
```

#### Legacy keys

Earlier versions of this page documented a different set of names. Three of them are still
accepted and translated for you, so existing pipelines keep working:

| Legacy key | Translated to |
| --- | --- |
| `country_code` | `gl` |
| `language` | `hl` |
| `page` | `start`, as `(page - 1) * 10` |

Two more, `search_type` and `light_request`, belonged to a retired version of the endpoint. They
are accepted but ignored -- passing them has no effect on the request. Drop them.

## Every endpoint: ScavioToolset

`ScavioToolset()` gives an `Agent` three tools that reach every Scavio endpoint:
`search_tools` finds the endpoint for a job, `get_tool_details` reads its inputs and credit
cost, and `call_tool` runs it. `ScavioToolset(platforms=[...])` instead registers every endpoint
of the named platforms as its own tool (`scavio_costco_gas`, ...).

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.websearch.scavio import ScavioToolset

# The agent searches for the right endpoint, reads its inputs and calls it.
agent = Agent(chat_generator=OpenAIChatGenerator(model="gpt-5-mini"), tools=ScavioToolset())
result = agent.run(messages=[ChatMessage.from_user("What is Costco charging for regular gas near 98052?")])

# Or every endpoint of a few platforms as its own tool.
retail = Agent(
    chat_generator=OpenAIChatGenerator(model="gpt-5-mini"),
    tools=ScavioToolset(platforms=["costco", "walmart"]),
)
```

`ScavioToolset` reads the tool list bundled with the `scavio` package and serializes by its
parameters, so pipelines that hold it save and load cleanly; the API key is a `Secret` read from
`SCAVIO_API_KEY` and is never written out. Searching and reading a tool's details are free;
calling a tool bills that endpoint's credits, stated in its description. An input the API
refuses comes back with the tool's schema and is not charged. Keep platform lists short: each
tool's definition is sent to the model on every turn, which is what the three agent tools avoid.

The endpoint reference lives at [scavio.dev/docs](https://scavio.dev/docs).

## License

`scavio-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.
