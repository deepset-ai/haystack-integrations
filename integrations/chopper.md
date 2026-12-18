---
layout: integration
name: Chopper
description: A local Ranker that also cuts the exact quotes answering the query out of the retrieved documents, in one pass of a small encoder
authors:
    - name: wiiiktor
      socials:
        github: wiiiktor
pypi: https://pypi.org/project/chopper-rag
repo: https://github.com/wiiiktor/chopper_demo
type: Ranker
report_issue: https://github.com/wiiiktor/chopper_demo/issues
version: Haystack 2.0
toc: true
---
### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Setup](#setup)
- [Usage](#usage)
- [License](#license)

## Overview

`ChopperDocumentCompressor` goes after a retriever. One pass of a fine-tuned encoder reads the query together with all
retrieved documents and gives two things:

- **A ranking** (`mode="rerank"`): the input documents, most relevant first (`top_k` of them), with the model's relevance
  as their `score`. Use it in place of a cross-encoder ranker.
- **Chops** (`mode="chop"`, the default): the documents are replaced by the exact quotes that answer the query, never
  rewritten. Each chop is a new `Document` that keeps its source document's `meta`, plus `chop_start` / `chop_end`
  (character offsets into the source `content`), `source_index`, `source_id` and `chop_score`. This keeps the prompt
  short and every quote traceable to its source.

Both modes also output a `decision`: `"ANSWER"` if the documents seem to contain the answer, `"SEARCH"` if the pipeline
should search again.

## Installation

```bash
pip install "chopper-rag[haystack]"
```

Tested in CI with `haystack-ai` 2.31.1 and 3.6.0, and against the newest release every week
([workflow](https://github.com/wiiiktor/chopper_demo/actions/workflows/chopper-rag-tests.yml)). The tests run the real
model, including a Haystack `Pipeline` that is serialized and loaded back.

## Setup

The model weights are downloaded from the Hugging Face Hub
([wiiiktor/chopper_mmbert](https://huggingface.co/wiiiktor/chopper_mmbert)) the first time the component warms up, and
cached locally after that. No account or API key is needed. Choose the size with `variant`:

| `variant` | Model | Download |
|---|---|---|
| `"base"` (default) | mmBERT-base, 0.31B parameters, multilingual | about 650 MB |
| `"small"` | mmBERT-small, 0.14B parameters, multilingual | about 315 MB |
| `"base-pl"` | pl-ModernBERT-base, 0.15B parameters, Polish | about 300 MB |

It runs on CPU or GPU: `device="auto"` (default) uses a CUDA GPU when one is available, or set `device="cpu"` /
`device="cuda"`.

## Usage

Chops after a retriever:

```python
from haystack import Document, Pipeline
from haystack.components.retrievers.in_memory import InMemoryBM25Retriever
from haystack.document_stores.in_memory import InMemoryDocumentStore
from chopper_rag.haystack import ChopperDocumentCompressor

store = InMemoryDocumentStore()
store.write_documents([
    Document(content="The Eiffel Tower is a wrought-iron lattice tower in Paris. It was completed in 1889."),
    Document(content="Mount Everest is the highest mountain above sea level."),
])

pipe = Pipeline()
pipe.add_component("retriever", InMemoryBM25Retriever(document_store=store, top_k=16))
pipe.add_component("chopper", ChopperDocumentCompressor(variant="small"))
pipe.connect("retriever.documents", "chopper.documents")

q = "When was the Eiffel Tower completed?"
out = pipe.run({"retriever": {"query": q}, "chopper": {"query": q}})
print([d.content for d in out["chopper"]["documents"]], out["chopper"]["decision"])
```

As a ranker, in place of a cross-encoder ranker:

```python
pipe.add_component("ranker", ChopperDocumentCompressor(variant="small", mode="rerank", top_k=5))
```

The component supports `to_dict` / `from_dict`, so pipelines that contain it can be saved and loaded as YAML. Haystack
3.x loads only components from trusted modules, so allow this one when loading:

```python
yaml_text = pipe.dumps()
pipe2 = Pipeline.loads(yaml_text, allowed_modules=["chopper_rag.haystack"])   # Haystack 3.x
```

## License

`chopper-rag` and the model weights are released under the MIT license.
