---
layout: integration
name: AI Stupid Level
description: Let benchmark scores pick the model for each Haystack call, using your own provider keys
authors:
    - name: AI Stupid Level
      socials:
        github: StudioPlatforms
        twitter: AIStupidlevel
        linkedin: https://www.linkedin.com/company/asl-aistupidlevel-info
pypi: https://pypi.org/project/haystack-ai/
repo: https://github.com/deepset-ai/haystack
type: Model Provider
report_issue: https://github.com/deepset-ai/haystack/issues
logo: /logos/aistupidlevel.svg
version: Haystack 3.0
toc: true
---

### Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [Sandbox key](#sandbox-key)
- [Usage](#usage)
- [Real routing](#real-routing)

## Overview

[AI Stupid Level](https://aistupidlevel.info) benchmarks models from OpenAI, Anthropic, Google, DeepSeek, Moonshot (Kimi) and Z.ai (GLM) on coding, reasoning and tool use. Its Smart Router is an OpenAI-compatible endpoint, `https://aistupidlevel.info/v1`, that uses the benchmark scores to choose the model for each request.

- **Routing from benchmark scores.** Instead of a model name, you pass a routing mode such as `auto-coding` or `auto-tooling`. You can still pin a specific model when you want one.
- **Your own provider keys.** For real routing you add your provider keys to your AI Stupid Level account. The router calls the chosen model with your key, so the provider bills you directly and AI Stupid Level adds no token markup.
- **You can see which model answered.** Each reply's `meta["model"]` names the model the router chose.

The router supports chat completions, streaming, tool calling and JSON output. It is text only, with no image, audio or file input.

## Installation

```bash
pip install haystack-ai
```

There is no separate package: the router works with Haystack's [`OpenAIChatGenerator`](https://docs.haystack.deepset.ai/docs/openaichatgenerator) pointed at `https://aistupidlevel.info/v1`.

## Sandbox key

You can run every example on this page without an account or a paid plan, using the public sandbox key:

```bash
export AISTUPIDLEVEL_API_KEY="aism_public_sandbox"
```

Every request made with this key runs in sandbox mode. The router makes its real routing decision for the mode you pass, then returns a placeholder answer instead of calling a provider:

- `replies[0].meta["model"]` is the model the router chose, for example `claude-opus-5-5` for `auto-coding`.
- `replies[0].text` is a placeholder, for example `Sandbox response from claude-opus-5-5 (anthropic). No provider was called and nothing was spent. You asked: "…"`.
- When you pass tools, the reply can be a tool call. Its arguments are placeholders built from the tool's parameters (a string becomes `"sandbox"`). When you send the tool's result back, the next reply is a placeholder answer that quotes the result.

Nothing is spent and nothing is logged. The sandbox key works for chat completions only, including streaming, and allows 30 requests a minute and 300 an hour from one IP address.

## Usage

### Using `OpenAIChatGenerator`

```python
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret

generator = OpenAIChatGenerator(
    api_key=Secret.from_env_var("AISTUPIDLEVEL_API_KEY"),
    api_base_url="https://aistupidlevel.info/v1",
    model="auto-coding",
)

messages = [ChatMessage.from_user("Write a Python function that checks whether a string is a palindrome.")]
response = generator.run(messages=messages)
print(response["replies"][0].text)           # a placeholder with the sandbox key
print(response["replies"][0].meta["model"])  # the model the router chose
```

### Routing modes

Pass one of these as `model`:

| Mode | What it picks |
| --- | --- |
| `auto-coding`, `auto-reasoning`, `auto-tooling`, `auto-best` | The best score on the coding, reasoning, tool-use or combined benchmarks |
| `auto-value`, `auto-value-coding`, `auto-value-reasoning`, `auto-value-tooling` | The most benchmark points per dollar, among models within 5 points of the best |
| `auto-fastest-quality` | The fastest model within 5 points of the best |
| `auto-cheapest`, `auto-fastest`, `auto-consistent` | The cheapest, fastest or steadiest model |
| `auto-task` | A strategy chosen from the request's content |
| `auto` | The strategy saved in your account preferences |
| `auto-split` | A custom split |

When the leading models are statistically tied, the router picks the cheapest one by default; with your own account you can choose the fastest or the highest-scoring one instead. To pin a model, pass its id instead, for example `claude-sonnet-5`. The router docs describe the [routing modes](https://aistupidlevel.info/router/docs#strategies) in detail.

### Use with a Haystack Agent

For an agent that calls tools, `auto-tooling` picks the model with the best tool-use score:

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.tools import tool
from haystack.utils import Secret


@tool
def weather(city: str) -> str:
    """Return the weather for a city."""
    return f"The weather in {city} is sunny and 22 degrees"


agent = Agent(
    chat_generator=OpenAIChatGenerator(
        api_key=Secret.from_env_var("AISTUPIDLEVEL_API_KEY"),
        api_base_url="https://aistupidlevel.info/v1",
        model="auto-tooling",
    ),
    tools=[weather],
)
result = agent.run(messages=[ChatMessage.from_user("What's the weather in Munich?")])
print(result["last_message"].text)
```

With the sandbox key, the agent calls `weather` with the placeholder city `"sandbox"`, runs the tool, and the final reply is a placeholder answer that quotes the tool's result.

## Real routing

Real routing needs a paid AI Stupid Level plan and your own provider keys. Start a plan at [aistupidlevel.info/pricing](https://aistupidlevel.info/pricing), add your OpenAI, Anthropic, Google, DeepSeek, Moonshot (Kimi) or Z.ai (GLM) keys to your account, and create a router key (it starts with `aism_`) at [aistupidlevel.info/router/keys](https://aistupidlevel.info/router/keys). Then use it in place of the sandbox key:

```bash
export AISTUPIDLEVEL_API_KEY="aism_..."
```

The examples above then return real answers from the chosen models, and the provider bills you directly. With your own key you can still use sandbox mode by sending the `X-ASL-Sandbox: true` header, for example with `http_client_kwargs={"headers": {"X-ASL-Sandbox": "true"}}` on `OpenAIChatGenerator`. The [router docs](https://aistupidlevel.info/router/docs) cover the rest.
