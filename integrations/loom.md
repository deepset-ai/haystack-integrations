---
layout: integration
name: Loom
description: Store Haystack documents in a Loom deployment and retrieve them with a native component.
authors:
    - name: ClickHouse
      socials:
        github: ClickHouse
pypi: https://pypi.org/project/clickhouse-loom/
repo: https://github.com/ClickHouse/loom
type: Document Store
report_issue: https://github.com/ClickHouse/loom/issues/new/choose
logo: /logos/loom.svg
version: Haystack >=3.5,<4
toc: true
---

### **Table of Contents**

- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [Limits](#limits)
- [License](#license)

## Overview

`LoomDocumentStore` stores native Haystack documents in a Loom deployment, and `LoomRetriever` returns them from Loom search. Import both from `loom.integrations.haystack`.

A running Loom server is required. Its indexing and search providers must be configured, and those providers may cost money. Document content, metadata and embeddings stay in that deployment. The adapter adds no database of its own.

`count_documents` and `filter_documents` read the whole store. Retrieval is capped at 100 chunk candidates, so a query can return fewer than `top_k` documents.

The `haystack` extra supports `haystack-ai>=3.5,<4`. Loom tests that range by installing `haystack-ai` 3.5.0 and the newest 3.x release the extra allows. The adapter tests pass on 3.5.0 and on 3.6.0, the current Haystack release. Haystack 4 stays outside the range until those tests cover it.

## Installation

Python 3.11 or later. The current Loom release is 1.4.2.

```bash
pip install "clickhouse-loom[haystack]"
```

Published 1.4.2 still requires `haystack-ai>=3.5,<3.6`. The widened range is in the Loom source and ships in the next release. Until that release is on PyPI, `pip install` resolves the 1.4.2 pin.

Set `LOOM_BASE_URL` to the server and `LOOM_API_KEY` to a token that can read and write knowledge in one namespace. The token is a Haystack `Secret` that names `LOOM_API_KEY` by default, so pipeline serialization keeps the variable name and not the token.

New Haystack 3.x releases are picked up by Loom's adapter CI, not by a dependency bot. The `sdk-python-adapters` job installs every direct requirement at its lower bound on Python 3.11, and the newest release each extra allows on Python 3.12. A Haystack release inside `haystack-ai>=3.5,<4` is installed on the next run of that job. Renovate in the Loom repository tracks container images only.

## Usage

This example writes one document and retrieves it. Replace `acme` and `support` with the token's organization and namespace.

```python
from haystack import Document, Pipeline
from haystack.components.writers import DocumentWriter
from loom.integrations.haystack import LoomDocumentStore, LoomRetriever

store = LoomDocumentStore("acme", "support")
DocumentWriter(store).run(
    documents=[
        Document(id="travel", content="Boarding starts 30 minutes before departure.")
    ]
)
pipeline = Pipeline()
pipeline.add_component("recall", LoomRetriever(store, top_k=5))
result = pipeline.run({"recall": {"query": "When does boarding start?"}})
for document in result["recall"]["documents"]:
    print(document.content)
```

`LoomRetriever` takes `top_k` from 1 to 100 and `search_mode` of `hybrid` (the default), `semantic` or `lexical`. It searches only this store in this namespace.

`DuplicatePolicy.NONE` has the same behavior as `FAIL`. A missing id raises `MissingDocumentError`. Loading a serialized pipeline that contains this adapter requires the application to trust `loom.integrations.haystack` under Haystack's module policy. The adapter does not register that trust. A pipeline built from the imported classes, as in the example, does not go through that check.

Documents in one namespace are shared inside that namespace. Use a separate namespace and a scoped token for an untrusted application.

The [Loom Haystack section](https://github.com/ClickHouse/loom/blob/main/docs/features/integrations/frameworks.md#haystack) covers connection fields, duplicate policies and partial writes.

## Limits

`count_documents` and `filter_documents` list every document in the store and download each one, then apply Haystack's filter to the full documents. On a large store that is a full read, with no snapshot across the pages.

Retrieval calls Loom search with 100 chunk candidates, which is the maximum one search returns. It keeps the first hit for each document and stops at `top_k`. Repeated chunks, or a document deleted between the search and the download, can leave fewer than `top_k` documents. Use Haystack's `FilterRetriever` on the same store when the task is to filter every document rather than rank a query.

## License

The SDK is licensed under Apache-2.0.
