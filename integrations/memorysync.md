---
layout: integration
name: MemorySync
description: Optional long-term memory for Haystack agents, scoped to each end user, through MemorySync's hosted MCP server
authors:
    - name: MemorySync
      socials:
        github: memorysyncio
        twitter: memorysyncio
        linkedin: https://www.linkedin.com/company/memorysyncio
pypi: https://pypi.org/project/mcp-haystack/
repo: https://github.com/memorysyncio/memorysync-plugins
type: Tool Integration
report_issue: https://github.com/memorysyncio/memorysync-plugins/issues
logo: /logos/memorysync.png
version: Haystack 2.0
toc: true
mcp: true
---

### **Table of Contents**

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
  - [Use with a Haystack Agent](#use-with-a-haystack-agent)
  - [Scope memory to each end user](#scope-memory-to-each-end-user)
  - [Choose which tools the agent gets](#choose-which-tools-the-agent-gets)
- [How it differs from the other memory integrations](#how-it-differs-from-the-other-memory-integrations)
- [License](#license)

## Overview

[MemorySync](https://memorysync.io) is a hosted long-term memory service for AI applications. It stores facts, preferences and decisions for each of your end users, and updates them when they change.

It is an optional addition to a Haystack agent. How an agent keeps state is up to you, and for many use cases the conversation history is enough. MemorySync is for the cases where something from one session has to be available in a later one, or in another application.

This integration has no package of its own. It uses `MCPToolset` from [`mcp-haystack`](https://haystack.deepset.ai/integrations/mcp) to connect an `Agent` to MemorySync's hosted MCP server at `https://mcp.memorysync.io/mcp`, over Streamable HTTP.

**Free plan:** 10,000 add requests and 1,000 retrievals a month, with no credit card and with the MCP server included. `add_memory` uses one add request. `search_memory` and `list_memories` use one retrieval each. The other tools are not counted. When a limit is reached, the tools return empty results and the agent keeps working.

## Installation

```bash
pip install mcp-haystack
```

[Create a MemorySync account](https://app.memorysync.io/register), then create an API key under **Settings → API Keys**. Set it together with the key for your chat generator:

```bash
export MEMORYSYNC_API_KEY="your-memorysync-api-key"
export OPENAI_API_KEY="your-openai-api-key"
```

## Usage

### Use with a Haystack Agent

The agent below decides when to search memory and when to add to it. It was tested against the live server with `haystack-ai` 3.6.0 and `mcp-haystack` 3.1.0, the current releases in December 2026.

```python
import time

from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret
from haystack_integrations.tools.mcp import MCPToolset, StreamableHttpServerInfo


def memory_tools(end_user_id: str, tool_names: list[str]) -> MCPToolset:
    """Return MemorySync tools that can only reach one end user's memories."""
    return MCPToolset(
        server_info=StreamableHttpServerInfo(
            url="https://mcp.memorysync.io/mcp",
            headers={
                "X-API-Key": Secret.from_env_var("MEMORYSYNC_API_KEY"),
                "X-End-User-ID": end_user_id,
            },
        ),
        tool_names=tool_names,
    )


agent = Agent(
    chat_generator=OpenAIChatGenerator(),
    tools=memory_tools("user-123", ["search_memory", "add_memory"]),
    system_prompt=(
        "You are a helpful assistant with long-term memory. "
        "Call search_memory when something from an earlier session could matter for the answer. "
        "Call add_memory when the user states a lasting fact, preference or decision."
    ),
)

# One session
agent.run(messages=[ChatMessage.from_user("I'm vegetarian, and I live in Lisbon.")])

# A new memory can be searched a few seconds after it is added
time.sleep(5)

# A later session: a new conversation, without the earlier messages
result = agent.run(messages=[ChatMessage.from_user("Suggest something to cook tonight.")])
print(result["last_message"].text)
```

### Scope memory to each end user

The `X-End-User-ID` header decides whose memories the tools can reach. Every tool on that connection searches, adds and deletes for that end user only.

- Your code sends the header. It is not a tool argument, so the model cannot change it.
- It is fixed for the connection, so create one toolset per end user and call `close()` on it when you are done.
- One `Agent` can serve many users: pass the toolset to the run, as in `agent.run(messages=messages, tools=memory_tools("user-456", ["search_memory"]))`.
- Take the ID from your own signed-in session. Use a stable ID of up to 128 characters, and not an email address.
- Always send it. Without the header, the tools work on the memories of the account that owns the API key.

### Choose which tools the agent gets

Pass `tool_names`, so that the agent only gets the tools it needs. These are the main ones:

| Tool | Access | What it does |
| --- | --- | --- |
| `search_memory` | Read | Returns the memories most relevant to a query. |
| `list_memories` | Read | Lists memories, newest first. |
| `get_related_memories` | Read | Returns the memories linked to a given one, including contradictions. |
| `add_memory` | Write | Extracts the lasting facts from a text and stores them. |
| `delete_memory` | Delete | Permanently deletes memories by ID, up to 100 in a call. |

With the function above, an agent that can look things up but never change memory gets these tools:

```python
read_only_tools = memory_tools(
    "user-123", ["search_memory", "list_memories", "get_related_memories"]
)
```

Without `tool_names`, the agent gets every tool that the API key allows. The full list, with the tools that delete in bulk, is in the [MemorySync documentation](https://docs.memorysync.io/mcp/tools).

The permissions of the API key are a second limit, enforced by the server. A new key can read and write, and **Delete** is off until you turn it on. A tool that the key does not allow is not offered, and `MCPToolset` raises an `MCPToolNotFoundError` if you ask for it. If you do give an agent `delete_memory`, let a person confirm the call first, for example with Haystack's `ConfirmationHook`.

## How it differs from the other memory integrations

| | MemorySync | [Mem0](https://haystack.deepset.ai/integrations/mem0) | [Cognee](https://haystack.deepset.ai/integrations/cognee) | [Hindsight](https://haystack.deepset.ai/integrations/hindsight) |
| --- | --- | --- | --- | --- |
| Package | `mcp-haystack` | `mem0-haystack` | `cognee-haystack` | `hindsight-haystack` |
| What you use in Haystack | Agent tools, over MCP | Agent tools, pipeline components and a memory store | Pipeline components and a memory store | Agent tools and a wrapper that adds memory automatically |
| Where the memory runs | Hosted by MemorySync | Mem0 Cloud | Your environment, with your LLM key | Hindsight Cloud or your own server |
| How a user is selected | `X-End-User-ID` header, fixed for the connection | `user_id` at run time | Dataset and session | Memory bank |

Choose Mem0 or Cognee if you want retriever and writer components in a pipeline, and Cognee or Hindsight if you want an open-source engine that you can host yourself. MemorySync fits when tools for an agent are all you need, or when the same memories should also be available in other MCP clients, such as Claude Code or Cursor.

## License

`mcp-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.

MemorySync is a hosted, closed-source service, provided under the [MemorySync terms](https://memorysync.io/legal/terms).
