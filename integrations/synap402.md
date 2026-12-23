---
layout: integration
name: Synap402
description: Use open models served by Synap402 through Haystack's OpenAIChatGenerator
authors:
    - name: Linkrra
      socials:
        github: weare-linkrra
pypi: https://pypi.org/project/haystack-ai/
repo: https://github.com/deepset-ai/haystack
type: Model Provider
report_issue: https://github.com/deepset-ai/haystack/issues
logo: /logos/synap402.png
version: Haystack 3.0
toc: true
---

### **Table of Contents**

- [Overview](#overview)
- [Usage](#usage)
- [Data handling](#data-handling)

## Overview

[Synap402](https://synap402.com) by Linkrra is an OpenAI-compatible inference API for open models. Because the API
follows the OpenAI chat completions format, Haystack's built-in `OpenAIChatGenerator` works with it directly: no
provider-specific package is needed.

Create a free API key on [synap402.com](https://synap402.com). A key from a Google or email sign-in can call
`qwen3-coder-30b` without credits, within a free daily allowance (current numbers on the docs page); other models
need credits. The API is described in the
[Synap402 documentation](https://synap402.com/docs). `GET https://synap402.com/v1/models` lists the model IDs
that are currently served, with their prices and context windows. Some IDs keep their vendor prefix, for example
`z-ai/glm-5.3`; pass the ID exactly as listed.

## Usage

```bash
pip install haystack-ai
export SYNAP_API_KEY="your-api-key"
```

### Using `OpenAIChatGenerator`

```python
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret

generator = OpenAIChatGenerator(
    api_key=Secret.from_env_var("SYNAP_API_KEY"),
    api_base_url="https://synap402.com/v1",
    model="qwen3-coder-30b",
)

result = generator.run([ChatMessage.from_user("Write a one-line Python function that reverses a string.")])
print(result["replies"][0].text)
```

### Streaming

```python
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.components.generators.utils import print_streaming_chunk
from haystack.dataclasses import ChatMessage
from haystack.utils import Secret

generator = OpenAIChatGenerator(
    api_key=Secret.from_env_var("SYNAP_API_KEY"),
    api_base_url="https://synap402.com/v1",
    model="qwen3-coder-30b",
    streaming_callback=print_streaming_chunk,
)

generator.run([ChatMessage.from_user("Count from 1 to 5, separated by spaces.")])
```

### Agent with a tool call

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.tools import tool
from haystack.utils import Secret


@tool
def get_weather(city: str) -> str:
    """Return the current weather for a city."""
    return f"It is sunny and 22 degrees Celsius in {city}."


agent = Agent(
    chat_generator=OpenAIChatGenerator(
        api_key=Secret.from_env_var("SYNAP_API_KEY"),
        api_base_url="https://synap402.com/v1",
        model="qwen3-coder-30b",
    ),
    tools=[get_weather],
)
agent.warm_up()

result = agent.run(messages=[ChatMessage.from_user("What is the weather in Berlin?")])
print(result["messages"][-1].text)
```

## Data handling

Each entry in `GET https://synap402.com/v1/models` states where that model is served, in its `route` field:

- `route: fleet` (`owned_by: pearlpool-fleet`): served first on dedicated GPUs that Linkrra operates. If no node
  is free, the request goes only to zero-data-retention partner endpoints, with data collection denied.
- `route: upstream`: served by zero-data-retention partner inference endpoints, with data collection denied.
- `route: alias`: the ID is a fixed name for the model in its `served_by` field, and it is handled exactly like
  that model.
- `route: router`: each request is answered by the model the router picks for that request, so its handling is
  that of any model the router may pick. `resolves_to` shows the current default, not a commitment. If you need a
  specific handling, pass a concrete model ID.

The free key (Google or email sign-in, no credits) is served only on Linkrra-operated GPUs and is never sent to a
partner provider, as stated on `https://synap402.com/api/account/free-tier`.

Some models can also be served by machines that outside owners connect to Linkrra. Such a machine serves a request
only through a separate lane that Linkrra opens for approved keys and models, and it receives the request itself and
nothing else: not your account, email or IP address, and no user or metadata field. Requests from OpenRouter, batch
jobs and trial keys never use that lane. These models carry the suffix
`:community` in their ID; none was listed when this page was checked on 2026-12-19, and `/v1/models` is the
current list.

What is stored: according to the [Synap402 privacy policy](https://synap402.com/privacy.html), prompt and
completion text of API requests, including any documents you send, is not retained and is not used to train models.
The token count, the model used and the timestamp of each request are recorded for billing, together with your
account. The policy also describes server logs kept for 14 days: for every request to the site, the IP address, the page
address, the referring page, the browser and the country, and for API clients also the client name and the wallet
address header they send. Linkrra requires everyone who runs a machine for it not to retain request content, and the policy states
that it cannot audit every machine; read the policy for the full terms before sending private documents.
