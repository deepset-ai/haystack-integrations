---
layout: integration
name: ShapelessAI
description: "Check connected social accounts and scheduled posts from Haystack with the ShapelessAI MCP server"
authors:
    - name: ShapelessAI
      socials:
        github: ShapelessAI
pypi: https://pypi.org/project/mcp-haystack/
repo: https://github.com/ShapelessAI/shapelessai
type: Tool Integration
report_issue: https://github.com/ShapelessAI/shapelessai/issues
logo: /logos/shapelessai.png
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

Before a launch, check which social accounts are connected and what is already scheduled. The ShapelessAI team maintains this integration. It uses Haystack's `MCPToolset` to connect to our hosted MCP server over Streamable HTTP.

**Free plan.** ShapelessAI includes the MCP server and 125 credits a month, with no card required. The example runs without a language model or a separate model API key.

## Installation

We tested this example with `haystack-ai` 3.6.0 and `mcp-haystack` 3.1.0.

```bash
pip install haystack-ai==3.6.0 mcp-haystack==3.1.0
```

## Usage

Create an API key in ShapelessAI Studio under API keys. Set the `SHAPELESSAI_API_KEY` environment variable in the process running Python. Keep the output private because it can include account details and unpublished posts.

```python
import json

from haystack.utils import Secret
from haystack_integrations.tools.mcp import MCPToolset, StreamableHttpServerInfo

toolset = MCPToolset(
    server_info=StreamableHttpServerInfo(
        url="https://shapelessai.com/mcp",
        token=Secret.from_env_var("SHAPELESSAI_API_KEY"),
    ),
    tool_names=["connections_list", "posts_list"],
    eager_connect=True,
)
try:
    tools = {tool.name: tool for tool in toolset}
    for name, filters in [("connections_list", {}), ("posts_list", {"status": "scheduled", "limit": 5})]:
        response = json.loads(tools[name].invoke(**filters))
        if response["isError"]:
            raise RuntimeError(f"{name} failed: {response['content']}")
        print(name, response["structuredContent"] or response["content"])
finally:
    toolset.close()
```

The first call lists connected accounts. The second returns up to five scheduled posts. An empty queue is normal if nothing is scheduled.

**Publishing warning.** Keep the same read-only `tool_names` filter when passing this toolset to a Haystack agent. `posts_create` publishes to real accounts and can publish immediately if you omit the schedule. To keep a draft for approval, generate the text locally and leave `posts_create` out of the toolset until a person approves it.

## License

The `mcp-haystack` client uses the Apache 2.0 license. ShapelessAI is a hosted service governed by its own terms.
