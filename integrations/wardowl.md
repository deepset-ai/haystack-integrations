---
layout: integration
name: Wardowl
description: Check document permissions for the signed-in user before passing results from a Haystack embedding retriever to PromptBuilder.
authors:
    - name: Syed Muzakkir Hussain
      socials:
        github: muzakkirhussain011
pypi: https://pypi.org/project/wardowl/
repo: https://github.com/muzakkirhussain011/wardowl
type: Custom Component
report_issue: https://github.com/muzakkirhussain011/wardowl/issues
logo: /logos/wardowl.png
version: Haystack 3.0
toc: true
---

### **Table of Contents**

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [Tested versions and support](#tested-versions-and-support)
- [License](#license)

## Overview

`WardowlRetriever` checks which documents the current user may read before passing them to the next Haystack component. For example, two employees can ask the same question about pay and get different source documents from a shared index.

### When are runtime filters enough?

Use Haystack's [runtime `filters`](https://docs.haystack.deepset.ai/docs/metadata-filtering) when trusted, up-to-date document metadata fully describes the access rule and the store can enforce it. For example, if users may read every document in their own tenant, your application can supply a mandatory tenant filter from the authenticated session.

Use Wardowl when a decision also depends on permissions held elsewhere, such as membership in a project that changed after indexing. Wardowl checks each candidate against the configured authorizer. It can consult OpenFGA, SpiceDB or OPA, evaluate a Cedar policy locally, or use document access lists as in the example below. An authorization error stops the run.

### Where the check runs

With an existing Haystack document store, `HaystackEmbeddingBackend` calls the store's embedding retriever. Wardowl checks permissions **after retrieval**. Raw candidates, including restricted text, reach your application first. Keep them out of logs, traces and other paths to the prompt. If restricted text must stay inside the store, enforce the access rule there.

Wardowl can fetch additional candidates when it rejects a hit. `top_k` is an upper limit. You can get fewer documents if too few are permitted or the search reaches its candidate limit. The component also returns `complete`, which is false when Wardowl knows results may be missing.

## Installation

The example uses Haystack's in-memory store and a local Qdrant store. It needs no API key or running database.

```bash
python -m pip install "wardowl[haystack]==3.3.0" "haystack-ai==3.6.0" "qdrant-haystack==15.0.1"
```

## Usage

### Run the same pipeline with two stores

The fixed vectors rank the HR document first for both users. With `top_k=1`, Alice in HR gets the salary figure. Bob in Engineering gets the next permitted document. Only the authorized text reaches `PromptBuilder`.

```python
from haystack import Document, Pipeline
from haystack.components.builders import PromptBuilder
from haystack.components.retrievers import InMemoryEmbeddingRetriever
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.retrievers.qdrant import QdrantEmbeddingRetriever
from haystack_integrations.document_stores.qdrant import QdrantDocumentStore

from wardowl import MetadataACLAuthorizer, PermissionedRetriever, Subject
from wardowl.haystack import HaystackEmbeddingBackend, WardowlRetriever


def build_pipeline(retriever):
    backend = HaystackEmbeddingBackend(retriever)
    search = PermissionedRetriever(backend, MetadataACLAuthorizer())
    pipe = Pipeline()
    pipe.add_component("search", WardowlRetriever(search, top_k=1))
    template = "{{ question }} {% for doc in documents %}{{ doc.content }}{% endfor %}"
    pipe.add_component("prompt", PromptBuilder(template=template, required_variables=["question", "documents"]))
    pipe.connect("search.documents", "prompt.documents")
    return pipe


def demo(store, retriever_class):
    # For an existing store with embeddings and permissions, skip these sample writes.
    store.write_documents(
        [
            Document(content="Grade 5 pays $90k.", embedding=[1.0, 0.0], meta={"allowed_groups": ["hr"]}),
            Document(content="Ask HR about pay bands.", embedding=[0.8, 0.6], meta={"allowed_groups": ["*"]}),
        ]
    )
    pipe = build_pipeline(retriever_class(document_store=store))
    question = "What does grade 5 pay?"
    for user in (Subject("Bob", groups=["engineering"]), Subject("Alice", groups=["hr"])):
        result = pipe.run(
            {
                "search": {"query": question, "query_embedding": [1.0, 0.0], "subject": user},
                "prompt": {"question": question},
            }
        )
        print(type(store).__name__, user.id, result["prompt"]["prompt"])


demo(InMemoryDocumentStore(), InMemoryEmbeddingRetriever)
demo(QdrantDocumentStore(location=":memory:", embedding_dim=2, progress_bar=False), QdrantEmbeddingRetriever)
```

Expected output

```text
InMemoryDocumentStore Bob What does grade 5 pay? Ask HR about pay bands.
InMemoryDocumentStore Alice What does grade 5 pay? Grade 5 pays $90k.
QdrantDocumentStore Bob What does grade 5 pay? Ask HR about pay bands.
QdrantDocumentStore Alice What does grade 5 pay? Grade 5 pays $90k.
```

### Connect an existing store

Pass your store's embedding retriever to `build_pipeline` and skip the sample writes. Its synchronous `run` method must accept `query_embedding` and `top_k` and return ranked, scored text documents with stable IDs. Use the same embedding model for indexing and queries.

Build `Subject` from the authenticated session on every run. With `MetadataACLAuthorizer`, `allowed_groups=["*"]` grants everyone access. A document with neither `allowed_users` nor `allowed_groups` is denied to everyone. For a shared multi-tenant index, [combine tenant isolation with the document rule](https://muzakkirhussain011.github.io/wardowl/combining.html). The [Haystack guide](https://muzakkirhussain011.github.io/wardowl/integrations/haystack.html#use-an-existing-haystack-document-store) covers the adapter and its limits.

## Tested versions and support

Both stores were tested with `wardowl==3.3.0` and `qdrant-haystack==15.0.1` on two Haystack versions, `haystack-ai==3.5.0` and `haystack-ai==3.6.0`. The [Wardowl 3.3.0 acceptance run](https://github.com/muzakkirhussain011/wardowl/actions/runs/49878204848/job/153712500378) used `haystack-ai==3.5.0`.

Wardowl's latest minor release receives all fixes. When a new minor release ships, the previous release line receives security fixes for six months. Published end dates are honored even if another release ships sooner. See the [support table in SECURITY.md](https://github.com/muzakkirhussain011/wardowl/blob/main/SECURITY.md#supported-versions) for each line's end date.

## License

Wardowl is distributed under the [MIT license](https://github.com/muzakkirhussain011/wardowl/blob/main/LICENSE).
