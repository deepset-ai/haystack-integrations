---
layout: integration
name: polanon
description: Reversible PII masking for RAG, Polish-first, with stable tokens so that masked questions find masked documents
authors:
    - name: boromat
      socials:
        github: boromat
pypi: https://pypi.org/project/polanon/
repo: https://github.com/boromat/polanon
type: Custom Component
report_issue: https://github.com/boromat/polanon/issues
version: Haystack 3.0
toc: true
---

### **Table of Contents**

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

[polanon](https://github.com/boromat/polanon) replaces personal data with tokens such as
`<OSOBA_482193047556>` before text reaches an embedder, a document store or a model, and puts the
originals back into the answer, also while it streams. It validates the checksums of Polish
identifiers (PESEL, NIP, REGON, ID card, IBAN, payment cards, land register and KSeF invoice
numbers) and reads Polish first names with their surnames in all seven grammatical cases, without a
language model; e-mail addresses, phone numbers, addresses, secrets and foreign invoices are covered
too.

For retrieval, tokens are computed with HMAC-SHA256 under a secret key: the same person gets the
same token in every document and in every question, also when the name stands in another case
("Jan Kowalski", "Jana Kowalskiego"). A masked question therefore finds the masked passages, while
the document store, the embeddings and the prompt hold no names, numbers or addresses.

### The mapping store holds the originals

The original values are kept in the application's mapping store, the `store` you pass to the
components, and nowhere else: polanon never writes them to a document's content, `meta` or `id`.
That store is sensitive data you have to protect. Whoever reads it can turn every token back into
a name, a PESEL number or an address, so guard it as you guard the source documents:

- encrypt the values it holds (`StoredValue.value`) and keep it apart from the document store;
- let only the application that restores answers read it, and keep it, like `POLANON_KEY`, out of
  logs and of backups that are less protected than the documents;
- `InMemoryMappingStore` is for examples and tests; in production, implement `MappingStore` (two
  methods, `get` and `add`) over an encrypted table of your own;
- to erase a person, delete the passages that hold their token too, since deleting the store's
  entries alone does not unlink them; the
  [README](https://github.com/boromat/polanon#masking-for-rag-and-search-indexes) says how.

Haystack's content tracing records what every component receives, and the masker receives the
originals, so keep `HAYSTACK_CONTENT_TRACING_ENABLED` off, as it is by default.

### How well it masks

Measured on 1,000 Polish texts from ai4privacy's
[OpenPII](https://huggingface.co/datasets/ai4privacy/pii-masking-openpii-1m) (CC-BY-4.0) that
polanon was never tuned on, with 5,255 annotated values:

| Configuration | Values masked whole | Spans masked outside the values |
|---|---:|---:|
| polanon 0.5.1, rules alone (the components' default) | 53% | 105 |
| polanon 0.5.1, `with_ner=True` with spaCy's `pl_core_news_md` | 72% | 299 |
| Presidio 2.2.366, set up for Polish with the same model | 66% | 2,640 |

The method, the data and what is missed and why are in the
[benchmark notes](https://github.com/boromat/polanon/blob/main/benchmarks/README.md#on-data-polanon-was-never-tuned-on);
[`benchmarks/run_external.py`](https://github.com/boromat/polanon/blob/main/benchmarks/run_external.py)
produces these figures and downloads the data on first use.

## Installation

```bash
pip install "polanon[haystack]"
```

The maskers use rules alone by default. For places, and names no rule reads, install the language
model and pass `with_ner=True` to both maskers:

```bash
pip install "polanon[haystack,ner]"
python -m spacy download pl_core_news_md
```

Set the key, 32 random bytes in hexadecimal, in the `POLANON_KEY` environment variable:
`python -c "import secrets; print(secrets.token_hex(32))"`. Keep it in a secret manager; a new key
changes every token, so the index has to be built again.

Haystack reports how its pipelines are used to its own servers unless
`HAYSTACK_TELEMETRY_ENABLED=False` is set; polanon sends nothing. Where nothing but the masked
calls should leave the machine, set it.

## Usage

### Components

- `PolanonDocumentMasker`: masks documents before the splitter and the embedder of an indexing
  pipeline, and writes what the tokens stand for to the mapping store.
- `PolanonQueryMasker`: masks a question with the tokens of the documents; its `query` goes to the
  text embedder and the prompt builder, its `mapping` to the restorer.
- `PolanonRestorer`: restores the generator's replies and the documents found, for the reader.
- `PolanonStreamRestorer`: a streaming callback that restores a streamed answer, holding back a
  token cut between chunks.

### Use polanon in a RAG pipeline

This example runs offline: Haystack's mock embedders and chat generator stand in for real ones,
which receive masked text only in the same places.

```python
import os
import secrets

from haystack import Document, Pipeline
from haystack.components.builders import ChatPromptBuilder
from haystack.components.embedders import MockDocumentEmbedder, MockTextEmbedder
from haystack.components.generators.chat import MockChatGenerator
from haystack.components.preprocessors import DocumentSplitter
from haystack.components.retrievers.in_memory import InMemoryEmbeddingRetriever
from haystack.components.writers import DocumentWriter
from haystack.dataclasses import ChatMessage
from haystack.document_stores.in_memory import InMemoryDocumentStore
from polanon import InMemoryMappingStore, tokens_in
from polanon.integrations.haystack import (
    PolanonDocumentMasker,
    PolanonQueryMasker,
    PolanonRestorer,
)

# A key for this run only. In production: 32 random bytes from a secret manager, the same in
# every process that indexes or asks.
os.environ.setdefault("POLANON_KEY", secrets.token_hex(32))

seen: dict[str, int] = {}


def embed(text: str) -> list[float]:
    """A stand-in embedder, one dimension per token: texts that share a token are close."""
    vector = [0.0] * 16
    for token in tokens_in(text):
        vector[seen.setdefault(token, len(seen))] = 1.0
    return vector


def stand_in_model(messages: list[ChatMessage]) -> ChatMessage:
    """A stand-in model that answers with the passage it was given, tokens and all."""
    return ChatMessage.from_assistant(messages[-1].text.splitlines()[-1])


document_store = InMemoryDocumentStore()
mappings = InMemoryMappingStore()  # holds the original values: protect it, see above

indexing = Pipeline()
indexing.add_component("mask", PolanonDocumentMasker(store=mappings))
indexing.add_component("split", DocumentSplitter(split_by="period", split_length=1))
indexing.add_component("embed", MockDocumentEmbedder(embedding_fn=embed))
indexing.add_component("write", DocumentWriter(document_store))
indexing.connect("mask", "split")
indexing.connect("split", "embed")
indexing.connect("embed", "write")

template = [
    ChatMessage.from_user(
        "{{ query }}\n{% for document in documents %}{{ document.content }}\n{% endfor %}"
    )
]
asking = Pipeline()
asking.add_component("mask", PolanonQueryMasker(store=mappings))
asking.add_component("embed", MockTextEmbedder(embedding_fn=embed))
asking.add_component("retrieve", InMemoryEmbeddingRetriever(document_store, top_k=1))
asking.add_component("prompt", ChatPromptBuilder(template=template, required_variables="*"))
asking.add_component("llm", MockChatGenerator(response_fn=stand_in_model))
asking.add_component("restore", PolanonRestorer(store=mappings))
asking.connect("mask.query", "embed.text")
asking.connect("mask.query", "prompt.query")
asking.connect("embed.embedding", "retrieve.query_embedding")
asking.connect("retrieve.documents", "prompt.documents")
asking.connect("retrieve.documents", "restore.documents")
asking.connect("prompt.prompt", "llm.messages")
asking.connect("llm.replies", "restore.replies")
asking.connect("mask.mapping", "restore.mapping")

documents = [
    Document(content="Umowę serwisową podpisał Jan Kowalski, PESEL 50810112354."),
    Document(content="Awarię drukarki zgłosiła Anna Nowak."),
]
indexing.run({"mask": {"documents": documents}})
for document in document_store.filter_documents():
    print(document.content)  # tokens only: Umowę serwisową podpisał <OSOBA_…>, PESEL <PESEL_…>.

result = asking.run(
    {"mask": {"query": "Co podpisał Jan Kowalski?"}}, include_outputs_from={"llm"}
)
print(result["llm"]["replies"][0].text)  # what the model wrote, with tokens
print(result["restore"]["replies"][0].text)  # Umowę serwisową podpisał Jan Kowalski, PESEL 50810112354.
```

The masker comes before the splitter, so a whole document is read and a company or an address is
masked where it stands. To restore a streamed answer, give the query masker and the generator the
same `PolanonStreamRestorer`:
`asking.run({"mask": {"query": question, "stream": stream}, "llm": {"streaming_callback": stream}})`.
[examples/haystack_rag.py](https://github.com/boromat/polanon/blob/main/examples/haystack_rag.py)
does that offline, and
[examples/haystack_openai.py](https://github.com/boromat/polanon/blob/main/examples/haystack_openai.py)
is the same pipeline with OpenAI's embedder and model. To load a saved pipeline, allow this module
and the module of your mapping store:
`Pipeline.loads(text, allowed_modules=["polanon.integrations.haystack", "myapp.vault"])`.

### License

`polanon` is distributed under the terms of the
[MIT](https://github.com/boromat/polanon/blob/main/LICENSE) license.
