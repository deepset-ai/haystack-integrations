---
layout: integration
name: Ace Data Cloud MCP Tools
description: Use service-specific Ace Data Cloud tools for search, image, music, and video workflows from Haystack.
authors:
    - name: Ace Data Cloud
      socials:
        github: AceDataCloud
repo: https://github.com/AceDataCloud/MCPs
report_issue: https://github.com/AceDataCloud/MCPs/issues
type: Tool Integration
logo: /logos/acedatacloud.png
version: Haystack 3.6
mcp: true
---

## Choose a service

Each Ace Data Cloud MCP server exposes tools for one service. For example, a research assistant can use Google Search, while a music workflow can use Suno. Install the package for the service you need and select its tools explicitly in Haystack. The package index lists the available servers and their setup instructions. [Ace Data Cloud MCP packages](https://github.com/AceDataCloud/MCPs)

## Try the Suno model list

You can install the packages and read the built-in model list for free. The local model-list tool makes no generation request. For authenticated operations, create an application, enable the relevant service, and set its key in the environment. A trial account can use any credit allowance shown in its dashboard. Generating music spends metered credits. [Application dashboard](https://platform.acedata.cloud/console/applications) · [Suno tools and setup](https://github.com/AceDataCloud/SunoMCP)

The following example was tested with Python 3.12 and these package versions in an activated virtual environment.

```bash
python -m pip install haystack-ai==3.6.0 mcp-haystack==3.1.0 mcp-suno==2026.12.15.2
```

Set `SUNO_ACE_TOKEN` to an application key for task lookup. To try just the local model list, a placeholder value works. The example exposes two tools and calls only `suno_list_models`.

```python
import os
from shutil import which

from haystack_integrations.tools.mcp import MCPToolset, StdioServerInfo

suno = MCPToolset(
    server_info=StdioServerInfo(
        command=which("mcp-suno") or "mcp-suno",
        env={"ACEDATACLOUD_API_TOKEN": os.environ["SUNO_ACE_TOKEN"]},
    ),
    tool_names=["suno_list_models", "suno_get_task"],
    eager_connect=True,
)
try:
    tools = {tool.name: tool for tool in suno}
    print(tools["suno_list_models"].invoke())
finally:
    suno.close()
```

To check a job your workflow already submitted, call `suno_get_task` with its original task ID and an application key with lookup access. To create music, explicitly add `suno_generate_music` or `suno_generate_custom_music` to `tool_names`. These tools submit metered jobs. Ask the user before spending credits, keep the returned ID, and use that ID for subsequent lookups. [Suno tool reference](https://github.com/AceDataCloud/SunoMCP)

The earlier integration check used Haystack 3.5.0 and mcp-haystack 2.2.0 for tool discovery across 23 service packages or profiles. The current-version example above exercises the Suno package. [Original validation](https://github.com/deepset-ai/haystack-integrations/issues/797)
