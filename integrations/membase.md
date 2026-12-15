---
layout: integration
name: Membase
description: Add persistent, cross-session long-term memory to Haystack agents and pipelines with Membase
authors:
    - name: Membase
      socials:
        github: membaseai
        twitter: Membase_
pypi: https://pypi.org/project/membase-haystack/
repo: https://github.com/membaseai/membase/tree/main/integrations/haystack
type: Memory Store
report_issue: https://github.com/membaseai/membase/issues
logo: /logos/membase.png
version: Haystack 3.6
toc: true
---

### **Table of Contents**

- [Overview](#overview)
- [Installation](#installation)
  - [Hosted mode](#hosted-mode)
  - [Key permissions](#key-permissions)
  - [Local mode](#local-mode)
- [Usage](#usage)
  - [Components](#components)
  - [Use with a Haystack Agent](#use-with-a-haystack-agent)
  - [Use in a Pipeline](#use-in-a-pipeline)
- [Failure behaviour](#failure-behaviour)
- [License](#license)

## Overview

[Membase](https://membase.com) is a long-term memory layer that a user keeps across the AI tools they use. Memory lives in named Memories, and every search result names the Memory it came from, so the model can cite where a fact was learned.

The `membase-haystack` package brings that memory to Haystack agents and pipelines. Saving is deliberate: the model saves a note in the user's own words when the user asks, and there is no delete tool.

More information:

- [Membase website](https://membase.com)
- [Membase documentation](https://docs.membase.com)
- [membase-haystack source](https://github.com/membaseai/membase/tree/main/integrations/haystack)

## Installation

The integration runs in one of two modes. Hosted mode is the default.

Requires Python 3.10+ and `haystack-ai` 2.18.0 or newer. The tests pass on `haystack-ai` 2.18.0 through 3.6.0.

### Hosted mode

Hosted mode uses your memory at [membase.com](https://membase.com), the same memory your other AI tools reach. It needs a **Membase account** and a **Membase API key**.

```bash
pip install membase-haystack
```

Create a developer key in the [Membase app](https://app.membase.com) under **Connect › Developer keys** and export it:

```bash
export MEMBASE_API_KEY="your-membase-developer-key"
```

`MembaseMemoryStore()` reads `MEMBASE_API_KEY` from the environment, or takes the key as a Haystack `Secret`.

### Key permissions

A developer key is either **Read** or **Read & write**. You choose the level, and which Memories the key reaches, when you create it.

| | Read | Read & write |
|---|---|---|
| `membase_search`, `search_memories`, `MembaseMemoryRetriever` | ✅ | ✅ |
| `membase_profile`, `profile()` (needs **Profile** ticked on the key) | ✅ | ✅ |
| `membase_save`, `add_memories` | ❌ | ✅, if the key reaches exactly one Memory |

No key level can delete through this integration, because it has no delete tool. With a Read key, leave saving out of the agent's tools:

```python
tools = membase_tools(store, tools=("search", "profile"))
```

### Local mode

The `[local]` extra runs the Membase memory engine on your machine instead, so local mode needs no Membase account and no Membase key.

```bash
pip install 'membase-haystack[local]'
export OPENAI_API_KEY="your-openai-key"   # the local engine needs an OpenAI key
```

```python
store = MembaseMemoryStore(local="~/.membase")   # a directory; it holds the memory
```

The extra installs `membase-ai[local]`, which adds the compiled engine (`membase-core`) and the MCP library. The engine needs **Python 3.12 or 3.13**. On older Pythons the extra installs no engine, and the store's first call (or `warm_up()`) raises an error that says why. The search, save and profile calls are the same in both modes.

## Usage

### Components

This integration introduces:

- `MembaseMemoryStore`: the memory store. It owns the Membase client and offers `search_memories` (system `ChatMessage`s, each prefixed with its Memory in brackets), `add_memories` (saves the user messages' text as one note) and `profile`. The key is a Haystack `Secret`, so the store serializes with a pipeline.
- `MembaseMemoryRetriever`: a pipeline component that returns the relevant memories as system `ChatMessage`s. Its search is time-boxed (8 seconds by default; see [Failure behaviour](#failure-behaviour)).
- `membase_tools(store)`: `membase_search`, `membase_save` and `membase_profile` as Haystack `Tool`s for an `Agent`.

### Use with a Haystack Agent

Use the tools when the Agent should decide when to search and save:

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from membase_haystack import MembaseMemoryStore, membase_tools

store = MembaseMemoryStore()  # reads MEMBASE_API_KEY

agent = Agent(
    chat_generator=OpenAIChatGenerator(),
    tools=membase_tools(store),
    system_prompt=(
        "You are a helpful assistant with long-term memory. Search Membase before answering anything that "
        "may depend on what the user told you before, and cite the Memory in brackets. Save to Membase only "
        "when the user asks you to remember something."
    ),
)

result = agent.run(messages=[ChatMessage.from_user("Which database did we pick for the ledger?")])
print(result["last_message"].text)
```

### Use in a Pipeline

Use `MembaseMemoryRetriever` to put the relevant memories in front of the model on every run:

```python
from haystack import Pipeline
from haystack.components.builders import ChatPromptBuilder
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from membase_haystack import MembaseMemoryRetriever, MembaseMemoryStore

template = [
    ChatMessage.from_system(
        "Memory from Membase (cite the Memory in brackets):\n{% for m in memories %}{{ m.text }}\n{% endfor %}"
    ),
    ChatMessage.from_user("{{ question }}"),
]

pipeline = Pipeline()
pipeline.add_component("memory", MembaseMemoryRetriever(memory_store=MembaseMemoryStore(), top_k=5))
pipeline.add_component("prompt", ChatPromptBuilder(template=template, required_variables=["question"]))
pipeline.add_component("llm", OpenAIChatGenerator())
pipeline.connect("memory.memories", "prompt.memories")
pipeline.connect("prompt.prompt", "llm.messages")

question = "Which database did we pick for the ledger?"
result = pipeline.run({"memory": {"query": question}, "prompt": {"question": question}})
print(result["llm"]["replies"][0].text)
```

A Membase key belongs to one person's account, so one `MembaseMemoryStore` serves one person. In a multi-user app, build the store per user from that user's own key, for example `MembaseMemoryStore(api_key=Secret.from_token(user_key))`.

The store and the retriever serialize with the pipeline. The key is written as a `Secret`, so a key read from an environment variable stays a reference, and a token key refuses to serialize. Haystack 3 loads only components from modules on its deserialization allowlist. Allow this package before you load a saved pipeline:

```python
from haystack.core.serialization import allow_deserialization_module

allow_deserialization_module("membase_haystack.memory")
pipeline = Pipeline.loads(saved)
```

You can set `HAYSTACK_DESERIALIZATION_ALLOWLIST=membase_haystack.memory` instead. Haystack 2 needs neither.

For more options and the full API, see the [package README](https://github.com/membaseai/membase/tree/main/integrations/haystack#readme).

## Failure behaviour

**`MembaseMemoryRetriever` returns no memories when it times out.** It gives the search `recall_timeout` seconds (8 by default). If the search runs out of time, the retriever logs a warning and returns an empty `memories` list, and the pipeline goes on. The search keeps running in the background, so the memory is awake for the next run. The first search after a quiet spell can take up to a minute.

Set `recall_timeout=None` to wait for the client's own timeout instead.

**Every other retriever error is raised.** A missing or revoked key, a refused permission or a server error propagates out of the component, and so out of `Pipeline.run`. Only the timeout fails open.

**The Agent tools turn Membase errors into a sentence.** When the Membase API refuses or fails a call, `membase_search`, `membase_save` and `membase_profile` return a sentence the model can pass on to the user and the `Agent` run continues. Examples are a key that may not save, a rate limit, or a memory that is still waking up. A missing key is a configuration error and is raised. Call `store.warm_up()` to surface it before the first run.

## License

`membase-haystack` is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
