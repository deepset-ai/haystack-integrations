---
layout: integration
name: GridPin
description: "Geocode addresses and reverse geocode coordinates offline from a Haystack agent: GridPin's MCP server answers from one local file per country, with no API key"
authors:
    - name: GridPin
      socials:
        github: gridpin
pypi: https://pypi.org/project/gridpin-mcp/
repo: https://github.com/gridpin/gridpin
type: Tool Integration
report_issue: https://gridpin.dev/support
logo: /logos/gridpin.png
version: Haystack 2.0
toc: true
mcp: true
---
### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Country files](#country-files)
- [Usage](#usage)
- [Agent example](#agent-example)
- [Tested versions](#tested-versions)
- [License](#license)

## Overview

**[GridPin](https://gridpin.dev/from/mcp)** is an open-source geocoder that runs on your own machine. Each country is a single file. Once the file is downloaded, address to coordinates and coordinates to the nearest addresses are answered locally, with no API key and no rate limit.

The [`gridpin-mcp`](https://pypi.org/project/gridpin-mcp/) package exposes GridPin as a local [Model Context Protocol](https://modelcontextprotocol.io/) server over stdio. It has six tools:

| Tool | What it does |
|------|--------------|
| `list_countries` | Available countries, their file sizes, and which files are already downloaded |
| `download_sheet` | Downloads one country file and checks its SHA-256. This is the only tool that uses the network |
| `geocode` | Address text to ranked candidates with `lat`, `lon`, `precision` and `confidence` |
| `reverse` | Coordinates to the nearest addresses, each with `distance_m` |
| `batch` | Up to 1000 addresses of one country in one call, in input order |
| `extract_addresses` | Finds the addresses written in a free text and returns each with its coordinates |

Every result has a `precision`. `house` is the house itself; `street` and `city` are approximate, and a house number that the file does not have usually comes back as its street. An address that the file cannot place at all comes back as an empty result list.

This integration has no Haystack package of its own. It uses `MCPToolset` from [`mcp-haystack`](https://haystack.deepset.ai/integrations/mcp) to start `gridpin-mcp` and connect an agent to it.

## Installation

```bash
pip install haystack-ai mcp-haystack
```

The server is started with `uvx`, which comes with [uv](https://docs.astral.sh/uv/getting-started/installation/) and fetches `gridpin-mcp` from PyPI on first use. Without uv, run `pip install gridpin-mcp` in the same environment and use `StdioServerInfo(command="gridpin-mcp")` instead.

## Country files

**The first use of each country needs the network:** `download_sheet` fetches that country's file from `dl.gridpin.dev`. `geocode`, `reverse`, `batch` and `extract_addresses` then read the file from disk, and no address leaves the machine. Calling them before the download returns an error that names `download_sheet`.

Countries and file sizes in `gridpin-mcp` 0.10.0 (`list_countries` returns the current list):

| Country | Code | File size |
|---------|------|-----------|
| Australia | `au` | 130 MB |
| Belgium | `be` | 62 MB |
| Brazil | `br` | 677 MB |
| Canada | `ca` | 183 MB |
| Czechia | `cz` | 52 MB |
| France | `fr` | 365 MB |
| Germany | `de` | 256 MB |
| Italy | `it` | 247 MB |
| Mexico | `mx` | 156 MB |
| Netherlands | `nl` | 103 MB |
| New Zealand | `nz` | 29 MB |
| Poland | `pl` | 106 MB |
| Portugal | `pt` | 70 MB |
| Serbia | `rs` | 32 MB |
| Spain | `es` | 185 MB |
| United States | `us` | 1,452 MB |

Coverage differs between countries; each one is described on [gridpin.dev/countries](https://gridpin.dev/from/mcp/countries).

Files are stored in `~/.cache/gridpin/<data release>/`, for example `~/.cache/gridpin/v0.13.0/serbia.bin`. A `gridpin-mcp` version that ships a new data release downloads its files again into a new directory; the old directory can be deleted. To store the files elsewhere, pass the directory in the server environment:

```python
StdioServerInfo(command="uvx", args=["gridpin-mcp"], env={"GRIDPIN_HOME": "/path/to/dir"})
```

Setting `GRIDPIN_HOME` in `os.environ` of your Python process has no effect, because the MCP client passes only a few variables such as `PATH` and `HOME` to the server.

## Usage

Start the server and list its tools:

```python
from haystack_integrations.tools.mcp import MCPToolset, StdioServerInfo

server_info = StdioServerInfo(command="uvx", args=["gridpin-mcp"])
toolset = MCPToolset(server_info=server_info, invocation_timeout=600.0, eager_connect=True)

for tool in toolset.tools:
    print(f"{tool.name}: {tool.description}")
```

`invocation_timeout` is raised from its 30-second default because `download_sheet` fetches a whole country file in a single call. For the United States on a slow connection, raise it further.

The tools can be called directly, without a language model. Each call returns the MCP result as a JSON string; the tool output is under `structuredContent`:

```python
import json

tools = {tool.name: tool for tool in toolset.tools}

# Once per country. This is the only call that uses the network.
tools["download_sheet"].invoke(country="rs")

found = json.loads(tools["geocode"].invoke(query="Knez Mihailova 5, Beograd", country="rs"))
top = found["structuredContent"]["results"][0]
print(top["precision"], top["street"], top["housenumber"], top["lat"], top["lon"])
# house Kneza Mihaila 5 44.8154522 20.4593897

nearby = json.loads(tools["reverse"].invoke(lat=44.8125, lon=20.4612, country="rs", k=2))
for hit in nearby["structuredContent"]["results"]:
    print(hit["street"], hit["housenumber"], hit["distance_m"])
# Terazije 26 23.0
# Terazije 24 27.4

missing = json.loads(tools["geocode"].invoke(query="1 rue de la Paix, 75002 Paris", country="rs"))
print(missing["structuredContent"]["results"])
# []

toolset.close()
```

## Agent example

This agent runs entirely on your machine: the language model in [Ollama](https://haystack.deepset.ai/integrations/ollama), the addresses in GridPin. Install the generator and get a model that supports tools:

```bash
pip install ollama-haystack
ollama pull qwen3.5:4b
```

The system prompt tells the agent to download a country file only when it is missing and to report a miss instead of estimating coordinates:

```python
from haystack.components.agents import Agent
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.ollama import OllamaChatGenerator
from haystack_integrations.tools.mcp import MCPToolset, StdioServerInfo

toolset = MCPToolset(
    server_info=StdioServerInfo(command="uvx", args=["gridpin-mcp"]),
    invocation_timeout=600.0,
    eager_connect=True,
)

agent = Agent(
    chat_generator=OllamaChatGenerator(
        model="qwen3.5:4b", timeout=600, generation_kwargs={"num_ctx": 16384, "temperature": 0}
    ),
    tools=toolset,
    system_prompt="""You geocode addresses with the GridPin tools.
Call list_countries first. If the file for the address's country is not downloaded, call download_sheet once.
If geocode returns an empty result list, say that the address was not found; do not estimate coordinates.
Give the precision with every answer: street- and city-level results are approximate.""",
)

result = agent.run(
    messages=[
        ChatMessage.from_user(
            "Geocode 'Knez Mihailova 5, Beograd' and 'Bulevar oslobodjenja 1, Novi Sad' in Serbia, "
            "then tell me the nearest address to 44.8125, 20.4612."
        )
    ]
)

print(result["last_message"].text)
toolset.close()
```

## Tested versions

The code under "Usage" and "Agent example" was run as written on 19 December 2026 on macOS with Python 3.12. These were the current releases on that day:

| Package | Version |
|---------|---------|
| `haystack-ai` | 3.6.0 |
| `mcp-haystack` | 3.1.0 |
| `gridpin-mcp` | 0.10.0 |
| `ollama-haystack` | 7.2.5 |

The agent ran on Ollama 0.40.13 with `qwen3.5:4b`. It listed the countries, downloaded the Serbia file, geocoded both addresses at `house` precision and found the nearest address, Terazije 26. Smaller models may not call the tools reliably.

## License

`mcp-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.

GridPin and `gridpin-mcp` are distributed under the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license. The country files are built from open data; their sources and licenses are listed in [ATTRIBUTIONS.md](https://github.com/gridpin/gridpin/blob/main/ATTRIBUTIONS.md).
