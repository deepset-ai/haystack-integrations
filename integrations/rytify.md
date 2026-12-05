---
layout: integration
name: rytify
description: Verified facts with sources for Haystack agents, through the rytify MCP server
authors:
    - name: rytify
      socials:
        github: RYTIFY-ai
pypi: https://pypi.org/project/mcp-haystack/
repo: https://github.com/RYTIFY-ai/rytify-examples
type: Tool Integration
report_issue: https://github.com/RYTIFY-ai/rytify-examples/issues
logo: /logos/rytify.png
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

[rytify](https://rytify.com) is a knowledge base of verified facts for AI agents. Every fact comes with a source link, a verbatim quote, a date and a trust level (`confirmed`, `likely`, `disputed`). Companies are covered best (legal name, legal form, LEI and LEI status, headquarters, official website, parent company), with facts from official registers such as GLEIF and SEC EDGAR; countries, cities and official reference lists (currencies, software licenses) are also included.

rytify is served as a remote MCP server at `https://rytify.com/mcp` (Streamable HTTP). It is free and needs no API key. This integration doesn't ship its own package: it uses `mcp-haystack`'s `MCPToolset` to connect a Haystack agent to the rytify server. When rytify has no verified data or a name is ambiguous, it says so (`not_found`, `ambiguous`) instead of guessing, so your agent can ask the user rather than invent an answer.

Tools offered by the server:

| Tool | What it does |
| --- | --- |
| `get_profile` | Identity and key facts of a subject in one call (by name, LEI or website domain) |
| `ask` | Search verified facts by question or keywords, e.g. "SAP headquarters" |
| `get_topic` | All current facts about one subject with their evidence status |
| `get_fact` | One fact by id with its evidence chain and review history |
| `list_topics` | Overview of knowledge areas and subjects |
| `submit_knowledge` | Submit a missing fact with a public source; it is reviewed before publication |

## Installation

```bash
pip install haystack-ai mcp-haystack
```

## Usage

### Use rytify tools in an Agent

Load the read-only tools from the rytify MCP server with `MCPToolset` and give them to an `Agent`. This example uses `OpenAIChatGenerator` (set `OPENAI_API_KEY`); any chat generator with tool support works.

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack_integrations.tools.mcp import MCPToolset, StreamableHttpServerInfo

rytify = MCPToolset(
    server_info=StreamableHttpServerInfo(url="https://rytify.com/mcp"),
    tool_names=["get_profile", "ask", "get_fact"],
)

agent = Agent(
    chat_generator=OpenAIChatGenerator(model="gpt-4o-mini"),
    tools=rytify,
    system_prompt=(
        "Answer questions about companies with the rytify tools. Cite the source URL of every fact "
        "and mention its trust level when it is not 'confirmed'. If rytify returns 'ambiguous' or "
        "'not_found', ask the user instead of guessing."
    ),
    exit_conditions=["text"],
)

result = agent.run(messages=[ChatMessage.from_user("What is the LEI of SAP and where is it headquartered?")])
print(result["messages"][-1].text)
```

### Call a tool directly

```python
from haystack.tools import warm_up_tools
from haystack_integrations.tools.mcp import MCPToolset, StreamableHttpServerInfo

rytify = MCPToolset(
    server_info=StreamableHttpServerInfo(url="https://rytify.com/mcp"),
    tool_names=["get_profile"],
)
warm_up_tools(rytify)

get_profile = next(t for t in rytify if t.name == "get_profile")
print(get_profile.invoke(subject="Siemens", jurisdiction="DE"))
```

More examples (LangChain, LlamaIndex, n8n, plain HTTP) are in the [rytify-examples repository](https://github.com/RYTIFY-ai/rytify-examples). Setup guide for agents: [rytify.com/agents](https://rytify.com/agents).

### License

The example code is MIT licensed. The data is provided under the [rytify terms of use](https://rytify.com/terms); each fact names its original source. rytify provides facts with sources only, no investment, medical or legal advice.
