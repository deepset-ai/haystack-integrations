---
layout: integration
name: Hetzner
description: Use the Hetzner Inference API for open-weight LLMs hosted in Europe.
authors:
    - name: deepset
      socials:
        github: deepset-ai
        twitter: deepset_ai
        linkedin: https://www.linkedin.com/company/deepset-ai/
pypi: https://pypi.org/project/hetzner-haystack
repo: https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/hetzner
type: Model Provider
report_issue: https://github.com/deepset-ai/haystack-core-integrations/issues
logo: /logos/hetzner.png
version: Haystack 2.0
toc: true
enterprise: true
---

### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

The [Hetzner Inference API](https://docs.hetzner.com/ai/inference-api/overview/) serves open-weight LLMs from Hetzner's European data centers behind an OpenAI-compatible REST API. Once installed, you get access to the `HetznerChatGenerator`, which lets you call any of the models Hetzner serves.

These chat models are currently available:

- `Qwen/Qwen4-35B-A3B` (default): 1,048,576-token context window, accepts images alongside text
- `zai-org/GLM-5.3-Flash`: 1,048,576-token context window, accepts images alongside text
- `zai-org/GLM-5.3`: 1,048,576-token context window
- `Aleph-Alpha/Bienenelfe-1`: 262,144-token context window

Hetzner changes this selection over time, and the API returns a `401` error for models it doesn't serve. See [Hetzner's model list](https://docs.hetzner.com/ai/inference-api/models/models-and-licences) for the current models.

In order to follow along with this guide, you'll need a Hetzner API token for the Inference API. Add it as an environment variable, `HETZNER_API_KEY`.

## Installation

```bash
pip install hetzner-haystack
```

## Usage

You can use `HetznerChatGenerator` as a standalone component, within a [pipeline](https://docs.haystack.deepset.ai/docs/pipelines) or with the [Agent component](https://docs.haystack.deepset.ai/docs/agent).

Here's an example of using it as a standalone component:

```python
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.hetzner import HetznerChatGenerator

client = HetznerChatGenerator()  # defaults to "Qwen/Qwen4-35B-A3B"
response = client.run(
    [ChatMessage.from_user("What are Agentic Pipelines? Be brief.")]
)
print(response["replies"][0].text)
```

`HetznerChatGenerator` also supports streaming responses if you pass a streaming callback:

```python
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.hetzner import HetznerChatGenerator

def show(chunk):                              # simple streaming callback
    print(chunk.content, end="", flush=True)

client = HetznerChatGenerator(
    model="zai-org/GLM-5.3-Flash",
    streaming_callback=show,
    generation_kwargs={"max_tokens": 1000, "temperature": 0.7, "top_p": 0.9},
)

client.run([ChatMessage.from_user("Summarize RAG in two lines.")])
```

The default model accepts images, so you can pass them along with your prompt:

```python
from haystack.dataclasses import ChatMessage, ImageContent
from haystack_integrations.components.generators.hetzner import HetznerChatGenerator

image = ImageContent.from_url(
    "https://cdn.hetzner.de/cdn/public/Uploads/Finnland_Luftaufnahme-v2.jpg"
)

client = HetznerChatGenerator()
response = client.run(
    [ChatMessage.from_user(content_parts=["Describe this image in one sentence.", image])]
)
print(response["replies"][0].text)
```

And here's how to use it in a pipeline:

```python
from haystack import Pipeline
from haystack.components.builders import ChatPromptBuilder
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.hetzner import HetznerChatGenerator

pipe = Pipeline()
pipe.add_component("builder", ChatPromptBuilder())
pipe.add_component("llm", HetznerChatGenerator())
pipe.connect("builder.prompt", "llm.messages")

messages = [
    ChatMessage.from_system("Give brief answers."),
    ChatMessage.from_user("Tell me about {{city}}"),
]

response = pipe.run(
    data={"builder": {"template": messages, "template_variables": {"city": "Nuremberg"}}},
)
print(response["llm"]["replies"][0].text)
```

### License

`hetzner-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.
