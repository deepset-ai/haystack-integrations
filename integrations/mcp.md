---
layout: integration
name: Model Context Protocol - MCP
description: Haystack Tool Integration with the MCP
authors:
    - name: deepset
      socials:
        github: deepset-ai
        twitter: haystack_ai
        linkedin: https://www.linkedin.com/company/deepset-ai/
pypi: https://pypi.org/project/mcp-haystack/
repo: https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/mcp
type: Tool Integration
report_issue: https://github.com/deepset-ai/haystack-core-integrations/issues
logo: /logos/mcp.png
version: Haystack 2.0
toc: true
---
### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [Examples](#examples)
- [License](#license)

## Overview

MCP Haystack Integration adds support for the Model Context Protocol (MCP) to Haystack. MCP is an open protocol that standardizes how applications provide context to LLMs, similar to how USB-C provides a standardized way to connect devices.

This integration allows you to easily connect external tools and services to your Haystack pipelines using the Model Context Protocol, enabling more powerful and flexible agentic applications.

## Installation

```bash
pip install mcp-haystack
```

## Usage

```python
from haystack_integrations.tools.mcp import MCPTool, StreamableHttpServerInfo

# Create an MCP tool that connects to an HTTP server
server_info = StreamableHttpServerInfo(url="http://localhost:8000/mcp")
tool = MCPTool(name="my_tool", server_info=server_info)

# Use the tool
result = tool.invoke(param1="value1", param2="value2")
```

### Authentication

`StreamableHttpServerInfo` and `SSEServerInfo` can authenticate to the server with a static `token`, custom `headers`, or OAuth 2.0 with the Client Credentials grant:

```python
from haystack.utils import Secret
from haystack_integrations.tools.mcp import MCPToolset, OAuthConfig, StreamableHttpServerInfo

server_info = StreamableHttpServerInfo(
    url="https://my-mcp-server.com/mcp",
    oauth_config=OAuthConfig(
        client_id="my-client-id",
        client_secret=Secret.from_env_var("MCP_CLIENT_SECRET"),
        issuer="https://auth.example.com",
    ),
)
toolset = MCPToolset(server_info=server_info)
```

The toolset finds the authorization server through the MCP server, requests an access token, and gets a new one when the current one is rejected. The client credentials are only sent to the authorization server named by `issuer`. OAuth requires `mcp-haystack>=3.0.0`. For more details, see the [MCPToolset docs](https://docs.haystack.deepset.ai/docs/mcptoolset#authenticating-to-the-server).

## Examples

Check out the examples directory to see practical demonstrations of how to integrate the MCPTool into Haystack's tooling architecture. These examples will help you get started quickly with your own agentic applications.

### What is uvx?

In some examples below, we use the `StdioServerInfo` class which relies on uvx behind the scenes. uvx is a convenient command from the uv package that runs Python tools in temporary, isolated environments. You only need to install uvx once, and it will automatically fetch any required packages on first use without needing manual installation.

### Example 1: MCP Server with Streamable HTTP Transport

This example demonstrates how to create a simple calculator server using MCP and connect to it using the MCPTool with streamable HTTP transport.

**Step 1: Run the MCP Server**

First, run the [server](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/mcp/examples/mcp_server.py) that exposes calculator functionality (addition and subtraction) via MCP:

```bash
python examples/mcp_server.py
```

This creates a FastMCP server with two tools:

- `add(a, b)`: Adds two numbers
- `subtract(a, b)`: Subtracts two numbers

The server runs on http://localhost:8000 by default using streamable HTTP transport.

**Step 2: Connect with the MCP Client**

In a separate terminal, run the [client](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/mcp/examples/mcp_client.py) that connects to the calculator server:

```bash
python examples/mcp_client.py
```

The client creates MCPTool instances that connect to the server, inspect the tool specifications, and invoke the calculator functions remotely.

### Example 2: MCP with StdIO Transport

This [example](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/mcp/examples/mcp_stdio_client.py) shows how to use MCPTool with stdio transport to execute a local program directly:

```bash
python examples/mcp_stdio_client.py
```

The example creates an MCPTool that uses stdio transport with StdioServerInfo, which automatically uses uvx behind the scenes to run the mcp-server-time tool without requiring manual installation. It queries the current time in different timezones (New York and Los Angeles) by invoking the tool with different parameters.

This demonstrates how MCPTool can work with local programs without running a separate server process, using standard input/output for communication.

### Example 3: MCPTool with a Haystack Agent

MCP servers are most commonly used to give an [`Agent`](https://docs.haystack.deepset.ai/docs/agent) access to external tools. This example shows an `Agent` that can check the current time using the `mcp-server-time` MCP server:

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from haystack_integrations.tools.mcp import MCPTool, StdioServerInfo

time_tool = MCPTool(
    name="get_current_time",
    server_info=StdioServerInfo(command="uvx", args=["mcp-server-time", "--local-timezone=Europe/Berlin"]),
)

agent = Agent(
    chat_generator=OpenAIChatGenerator(),
    tools=[time_tool],
    system_prompt="You are a helpful assistant that can check the current time in any city.",
)

result = agent.run(messages=[ChatMessage.from_user("What is the time in New York? Be brief.")])

print(result["last_message"].text)
```

The `Agent` decides on its own when to call `get_current_time`, invokes it through the MCP server, and uses the result to answer the question, looping until it has a final response.

### Example 4: MCPTool in a Haystack Pipeline

This [example](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/mcp/examples/time_pipeline.py) showcases how to use MCPTool with an `Agent` in a Haystack pipeline:

```python
from haystack import Pipeline
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from haystack_integrations.tools.mcp import MCPTool, StdioServerInfo

time_tool = MCPTool(
    name="get_current_time",
    server_info=StdioServerInfo(command="uvx", args=["mcp-server-time", "--local-timezone=Europe/Berlin"]),
)
pipeline = Pipeline()
pipeline.add_component("agent", Agent(chat_generator=OpenAIChatGenerator(model="gpt-4o-mini"), tools=[time_tool]))

user_input = "What is the time in New York? Be brief."  # can be any city
user_input_msg = ChatMessage.from_user(text=user_input)

result = pipeline.run({"agent": {"messages": [user_input_msg]}})

print(result["agent"]["messages"][-1].text)
```

When you run:

```bash
python examples/time_pipeline.py
```

The output will be something similar to:

```
The current time in New York is 1:57 PM.
```

In a nutshell, this example creates a pipeline with an `Agent` that:

1. Takes a user query about the current time in a city
2. Uses an OpenAI LLM to interpret the query and decide which tool to use
3. Invokes the MCP time tool with the appropriate parameters (using uvx behind the scenes)
4. Sends the tool's response back to the LLM to generate a final answer

This demonstrates how MCPTool can be seamlessly integrated into Haystack's agentic architecture, allowing LLMs to use external tools via the Model Context Protocol.

### Example 4: MCP Server Protected with OAuth

This example connects to an MCP server that only accepts OAuth access tokens.

**Step 1: Run the MCP Server**

Run the [server](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/mcp/examples/mcp_oauth_server.py). It starts an MCP server with `add` and `subtract` tools on http://127.0.0.1:8000/mcp, and a minimal authorization server on http://127.0.0.1:9000 that issues tokens with the Client Credentials grant:

```bash
python examples/mcp_oauth_server.py
```

The authorization server is for demonstration only. In practice, tokens come from your identity provider, such as Auth0, Keycloak, or Microsoft Entra ID.

**Step 2: Connect with the MCP Client**

In a separate terminal, run the [client](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/mcp/examples/mcp_oauth_client.py) with the client secret in an environment variable:

```bash
export MCP_CLIENT_SECRET=haystack-secret
python examples/mcp_oauth_client.py
```

The client creates an `MCPToolset` with an `OAuthConfig`, gets an access token from the authorization server, lists the server's tools, and calls `add`. The serialized toolset only contains a reference to the environment variable, never the secret or the token.

## License

`mcp-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.
