---
layout: integration
name: TogetherAI
description: Use the Together API for text generation models.
authors:
    - name: deepset 
      socials:
        github: deepset-ai
        twitter: deepset_ai
        linkedin: https://www.linkedin.com/company/deepset-ai/
pypi: https://pypi.org/project/togetherai-haystack
repo: https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/togetherai
type: Model Provider
report_issue: https://github.com/deepset-ai/haystack-core-integrations/issues
logo: /logos/togetherai.jpeg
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

Once installed you will have access to [TogetherAIChatGenerator](https://docs.haystack.deepset.ai/docs/togetheraichatgenerator) that allows
you to call any LLMs available on [TogetherAI](https://www.together.ai/), including:

- Z.ai's `zai-org/GLM-5.3-Flash` (default)
- DeepSeek's `deepseek-ai/DeepSeek-V4.1-Flash`
- Other open models from Qwen, Moonshot, NVIDIA, and more

For all available models, see [the TogetherAI docs](https://docs.together.ai/docs/serverless/models). TogetherAI regularly removes older models. If a request fails with `404 - Model not found`, check the list of [removed models](https://docs.together.ai/docs/deprecations).

In order to follow along with this guide, you'll need a TogetherAI API key. Add it as an environment variable, `TOGETHER_API_KEY`.

## Installation

```bash
pip install togetherai-haystack
```

## Usage
You can use [TogetherAIChatGenerator](https://docs.haystack.deepset.ai/docs/togetheraichatgenerator) as standalone, within a [pipeline](https://docs.haystack.deepset.ai/docs/pipelines) or with the [Agent component](https://docs.haystack.deepset.ai/docs/agent).

Here's an example of using it as a standalone component:

```python
import os
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.togetherai import TogetherAIChatGenerator

os.environ["TOGETHER_API_KEY"] = "YOUR_TOGETHER_API_KEY"

client = TogetherAIChatGenerator()
response = client.run(
    [ChatMessage.from_user("What are Agentic Pipelines? Be brief.")]
)
print(response["replies"][0].text)
```

`TogetherAIChatGenerator` also supports streaming responses if you pass a streaming callback:

```python
import os
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.togetherai import TogetherAIChatGenerator

os.environ["TOGETHER_API_KEY"] = "YOUR_TOGETHER_API_KEY"

def show(chunk):                              # simple streaming callback
    print(chunk.content, end="", flush=True)

client = TogetherAIChatGenerator(
    model="deepseek-ai/DeepSeek-V4.1-Flash",
    streaming_callback=show,
    generation_kwargs={"max_tokens": 1000, "temperature": 0.7, "top_p": 0.9},
)

response = client.run([ChatMessage.from_user("Summarize RAG in two lines.")])
print (response)

```

### License

`togetherai-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.
