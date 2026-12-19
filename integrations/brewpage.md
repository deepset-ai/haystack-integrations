---
layout: integration
name: BrewPage
description: Publish HTML, Markdown and files from Haystack and get a shareable link
authors:
    - name: Maksim Kochetkov
      socials:
        github: kochetkov-ma
pypi: https://pypi.org/project/mcp-haystack/
repo: https://github.com/kochetkov-ma/brewpage-openapi
type: Tool Integration
report_issue: https://github.com/kochetkov-ma/brewpage-openapi/issues
logo: /logos/brewpage.svg
version: Haystack 2.0
toc: true
mcp: true
---
### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

[BrewPage](https://brewpage.app) is a free hosting service for HTML pages, Markdown documents, small static sites, files, JSON documents and key-value data. A Haystack pipeline or agent can publish the report it generated and hand back a link. No account or API key is needed.

This integration doesn't ship its own package. It uses `MCPToolset` from `mcp-haystack` to connect Haystack to the BrewPage MCP server at `https://brewpage.app/mcp` over Streamable HTTP. The server exposes 13 tools, including `publish`, `update_publication` and `delete_publication`; the examples below load only the ones they need with `tool_names`. [Server source and tool reference](https://github.com/kochetkov-ma/brewpage-openapi/tree/main/mcp-server#tools)

> **Published content is public.** Anyone who has the link can open it without signing in. Content published with `public=True` is also listed in BrewPage's public gallery and may be indexed by search engines. Without `public=True` the page is unlisted and marked `noindex`, but the link is its only protection. Never publish secrets, credentials or personal data.

Good to know:

- Publications are temporary: you set how long each one stays, then it is deleted. See [BrewPage Help](https://brewpage.app/help) for the current limits.
- The server answers `429` with `Retry-After` when a rate limit is reached.

Disclosure: this page is maintained by the maker of BrewPage.

## Installation

```bash
pip install haystack-ai mcp-haystack
```

The examples were run on 19 December 2026 with `haystack-ai` 3.6.0, `mcp-haystack` 3.1.0 and Python 3.13.

## Usage

Connect to the server and list its tools:

```python
from haystack_integrations.tools.mcp import MCPToolset, StreamableHttpServerInfo

server_info = StreamableHttpServerInfo(url="https://brewpage.app/mcp")
toolset = MCPToolset(server_info=server_info, eager_connect=True)

for tool in toolset.tools:
    print(f"{tool.name}: {tool.description[:80]}")
toolset.close()
```

Publish a Markdown page that is deleted after one day. `tool_names` keeps every other tool out of reach:

```python
from haystack_integrations.tools.mcp import MCPToolset, StreamableHttpServerInfo

toolset = MCPToolset(
    server_info=StreamableHttpServerInfo(url="https://brewpage.app/mcp"),
    tool_names=["publish"],
    eager_connect=True,
)

publish = toolset.tools[0]
receipt = publish.invoke(
    content="# Haystack run report\n\nAll 12 pipeline checks passed.",
    format="markdown",
    ttlDays=1,
)
toolset.close()
```

The receipt contains the page link, an owner token and a management link. Share only the page link. The owner token and the management link let anyone change or delete the page, so keep them private; `update_publication` and `delete_publication` accept the owner token later.

To let an LLM decide when to publish, pass the same toolset to a chat generator or an `Agent`, as shown on the [MCP integration page](https://haystack.deepset.ai/integrations/mcp). The model then fills in the tool arguments itself, including `public`, so give it only content you are willing to publish.

## License

- `mcp-haystack` is distributed under the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.
- The [`brewpage-openapi`](https://github.com/kochetkov-ma/brewpage-openapi) repository (API contract and docs) is licensed under [Apache-2.0](https://github.com/kochetkov-ma/brewpage-openapi/blob/main/LICENSE). The MCP server in its `mcp-server` folder is licensed under [MIT](https://github.com/kochetkov-ma/brewpage-openapi/blob/main/mcp-server/LICENSE).
- BrewPage itself is a closed-source hosted service governed by its [terms](https://brewpage.app/terms).
