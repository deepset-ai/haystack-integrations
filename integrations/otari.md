---
layout: integration
name: Otari
description: Send LLM, embedding, rerank, web search, and web fetch calls through Otari, an open-source LLM gateway with API keys, budgets, and cost tracking.
authors:
    - name: deepset
      socials:
        github: deepset-ai
        twitter: deepset_ai
        linkedin: https://www.linkedin.com/company/deepset-ai/
pypi: https://pypi.org/project/otari-haystack
repo: https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/otari
type: Model Provider
report_issue: https://github.com/deepset-ai/haystack-core-integrations/issues
logo: /logos/otari.svg
version: Haystack 3.0
toc: true
enterprise: true
---

### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

[Otari](https://github.com/mozilla-ai/otari) is an open-source, OpenAI-compatible LLM gateway by mozilla.ai. It routes requests to over 40 model providers through one endpoint and adds API keys, budgets that are checked before each request, usage and cost tracking, and routing policies such as failover. It also runs web searches and fetches web pages for its callers. The provider credentials stay in the gateway, so your Haystack application only needs an Otari API key.

You can use [otari.ai](https://otari.ai), the gateway that mozilla.ai runs, or run Otari yourself. By default, the components call otari.ai at `https://api.otari.ai/api/v1`. For an account in otari.ai's EU region, whose API keys start with `otk_v1_eu_`, set `api_base_url` to `https://eu.api.otari.ai/api/v1`. For a gateway you run yourself, set `api_base_url` to its address followed by `/api/v1`, for example `http://localhost:8000/api/v1`. Instead of `api_base_url`, you can set the `OTARI_BASE_URL` environment variable.

Models are named with selectors that the gateway accepts, such as `openai:gpt-6.1-terra` or `anthropic:claude-sonnet-4-6`. The gateway needs a credential for each provider you use. On otari.ai, add a provider key on your organization's Providers page. On a gateway you run yourself, add the provider on the Providers page of its dashboard, or declare it in the gateway's `config.yml` as described in [Configuring a provider](https://github.com/mozilla-ai/otari/blob/main/docs/models.md#configuring-a-provider).

Web search and web fetch also need to be set up in the gateway. On otari.ai, open **Tools** and then **Web search** in your workspace, allow web search, and choose the search key to use, as described in [Web search](https://github.com/mozilla-ai/otari/blob/main/docs/web-search.md). On a gateway you run yourself, see [Direct search](https://github.com/mozilla-ai/otari/blob/main/docs/tools.md#direct-search) and [Direct fetch](https://github.com/mozilla-ai/otari/blob/main/docs/tools.md#direct-fetch) in the Otari docs.

To follow along with this guide, create an Otari API key and expose it as an environment variable, `OTARI_API_KEY`.

## Installation

```bash
pip install otari-haystack
```

## Usage

### Components

This integration introduces 6 components and 2 tools:

- The [`OtariChatGenerator`](https://docs.haystack.deepset.ai/docs/otarichatgenerator): Generates chat responses with models from any provider the gateway routes to. It supports streaming and tool calling, and reports which provider and model answered each request.
- The [`OtariTextEmbedder`](https://docs.haystack.deepset.ai/docs/otaritextembedder): Creates embeddings for texts, such as queries.
- The [`OtariDocumentEmbedder`](https://docs.haystack.deepset.ai/docs/otaridocumentembedder): Creates embeddings for Haystack Documents.
- The [`OtariRanker`](https://docs.haystack.deepset.ai/docs/otariranker): Reranks Documents by their relevance to a query.
- The [`OtariWebSearch`](https://docs.haystack.deepset.ai/docs/otariwebsearch): Searches the web and returns the results as Haystack Documents.
- The [`OtariFetcher`](https://docs.haystack.deepset.ai/docs/otarifetcher): Fetches web pages and returns their text as Haystack Documents.
- The [`OtariWebSearchTool`](https://docs.haystack.deepset.ai/docs/otariwebsearchtool) and the [`OtariWebFetchTool`](https://docs.haystack.deepset.ai/docs/otariwebfetchtool): Let an Agent search the web and read web pages.

### Use chat models

You can use `OtariChatGenerator` as a standalone component, within a [pipeline](https://docs.haystack.deepset.ai/docs/pipelines) or with the [Agent component](https://docs.haystack.deepset.ai/docs/agent).

```python
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.otari import OtariChatGenerator

client = OtariChatGenerator(model="openai:gpt-6.1-terra")
response = client.run([ChatMessage.from_user("What are Agentic Pipelines? Be brief.")])

print(response["replies"][0].text)
# >> Agentic pipelines are workflows in which an LLM-driven agent decides which steps
# >> to take, such as calling tools or retrieving data, to complete a task.
# The cost of the request in US dollars, when the gateway prices it
print(response["replies"][0].meta["usage"]["cost_usd"])
# >> 0.000279
```

To stream the response, pass a callback:

```python
from haystack.components.generators.utils import print_streaming_chunk
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.otari import OtariChatGenerator

client = OtariChatGenerator(streaming_callback=print_streaming_chunk)
client.run([ChatMessage.from_user("Summarize RAG in two lines.")])
```

### Track spend and routing

Set `conversation_id` to group the requests of one run into a session in the gateway, and `otari_tags` to tag their spend. The `otari` entry in the meta of each reply shows which provider and model answered, whether a fallback was used, and what the request cost.

```python
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.otari import OtariChatGenerator

client = OtariChatGenerator(otari_tags={"team": "docs"})
response = client.run(
    [ChatMessage.from_user("Explain cosine similarity in one sentence.")],
    conversation_id="run-42",
)

print(response["replies"][0].meta["otari"])
# >> {'provider': 'openai', 'model': 'gpt-6.1-terra', 'request_id': 'f2356542-9090-4f78-94fa-85f95859b896',
# >>  'attempt_count': 1, 'fallback': False, 'cost_usd': '0.000208', 'tool_cost_usd': '0.000000',
# >>  'pricing_source': 'organization'}
```

### List models

`OtariCatalog` lists the models, aliases, and routing policies that your API key can use, with the limits and capabilities that the gateway advertises for them.

```python
from haystack_integrations.common.otari import OtariCatalog

catalog = OtariCatalog()

for model in catalog.list_models():
    if model.profile.get("tool_calling"):
        print(model.id, model.profile.get("max_input_tokens"))
# >> alibaba/qwen3-32b 40960
# >> openai/gpt-6.1-terra 1050000
# >> ...
```

### Embed documents and queries

```python
from haystack import Document
from haystack_integrations.components.embedders.otari import (
    OtariDocumentEmbedder,
    OtariTextEmbedder,
)

# Embed documents before writing them to a document store
document_embedder = OtariDocumentEmbedder(model="openai:text-embedding-3-small")
documents_with_embeddings = document_embedder.run([Document(content="I love pizza!")])["documents"]

# Embed a query at search time
text_embedder = OtariTextEmbedder(model="openai:text-embedding-3-small")
query_embedding = text_embedder.run("What food do I love?")["embedding"]
```

### Rerank documents

```python
from haystack import Document
from haystack_integrations.components.rankers.otari import OtariRanker

ranker = OtariRanker(model="cohere:rerank-v3.5")

docs = [
    Document(content="The capital of Brazil is Brasilia."),
    Document(content="The capital of France is Paris."),
]
result = ranker.run(query="What is the capital of France?", documents=docs)
print(result["documents"][0].content)
# >> The capital of France is Paris.
```

### Search the web and fetch pages

`OtariWebSearch` returns search results as Documents together with their URLs, and `OtariFetcher` reads the pages at the URLs you give it.

```python
from haystack_integrations.components.fetchers.otari import OtariFetcher
from haystack_integrations.components.websearch.otari import OtariWebSearch

search_result = OtariWebSearch(top_k=3).run(query="What is Haystack by deepset?")
for document in search_result["documents"]:
    print(document.meta["title"], "-", document.meta["url"])
# >> What is Haystack? deepset’s open-source framework for produ… - https://www.promptlayer.com/glossary/haystack
# >> Haystack Enterprise Platform | Sovereign AI for Agents - https://www.deepset.ai/haystack-platform
# >> What is Haystack? 2026 Deepset RAG Guide - https://futureagi.com/blog/what-is-haystack-2026

# Read the pages behind the result URLs
fetch_result = OtariFetcher().run(urls=search_result["links"])
for document in fetch_result["documents"]:
    print(document.meta["url"], "-", len(document.content), "characters")
# >> https://www.promptlayer.com/glossary/haystack/ - 3516 characters
# >> https://www.deepset.ai/haystack-platform - 10000 characters
# >> https://futureagi.com/blog/what-is-haystack-2026/ - 10000 characters
```

### Give an Agent web access

`OtariWebSearchTool` and `OtariWebFetchTool` let an [Agent](https://docs.haystack.deepset.ai/docs/agent) search the web and read the pages it finds. `from_chat()` creates a tool for the same gateway and API key as the chat generator.

```python
from haystack.components.agents import Agent
from haystack.dataclasses import ChatMessage
from haystack_integrations.components.generators.otari import OtariChatGenerator
from haystack_integrations.tools.otari import OtariWebFetchTool, OtariWebSearchTool

generator = OtariChatGenerator()

agent = Agent(
    chat_generator=generator,
    tools=[
        OtariWebSearchTool.from_chat(generator, top_k=3),
        OtariWebFetchTool.from_chat(generator, max_chars=5000),
    ],
    system_prompt="Search the web, then read the most relevant page. Cite the URLs you use.",
)

result = agent.run(
    messages=[ChatMessage.from_user("What does the Haystack documentation say about Agents?")]
)

print(result["last_message"].text)
# >> Haystack describes agents as LLM-powered systems that use tools, memory, and
# >> reasoning to pursue a goal. ... [Haystack Agents documentation](https://docs.haystack.deepset.ai/docs/agents)
```

## License

`otari-haystack` is distributed under the terms of the [Apache-2.0 license](https://github.com/deepset-ai/haystack-core-integrations/blob/main/integrations/otari/LICENSE.txt).
