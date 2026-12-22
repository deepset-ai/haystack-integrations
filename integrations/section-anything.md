---
layout: integration
name: Section Anything
description: Split long PDFs into their sections, one Document per section with its heading path and pages. The default mode runs locally and calls no model.
authors:
    - name: Omniwot
      socials:
        github: Omniwot
pypi: https://pypi.org/project/section-anything-haystack
repo: https://github.com/Omniwot/section-anything/tree/main/packages/section-anything-haystack
type: Data Ingestion
report_issue: https://github.com/Omniwot/section-anything/issues
version: Haystack 2.0
toc: true
---
### **Table of Contents**
- [Overview](#overview)
- [Modes and costs](#modes-and-costs)
- [When to use it](#when-to-use-it)
- [Installation](#installation)
- [Usage](#usage)
- [What is tested](#what-is-tested)
- [License](#license)

## Overview

[Section Anything](https://github.com/Omniwot/section-anything) is a personal project: an open-source Python
library that splits long PDFs into their sections, with each heading, its level, its pages and the text under it.
This integration adds `SectionAnythingConverter`, which turns a PDF into one Haystack `Document` per section, with
the heading path, level, numbering, pages and character span in the metadata. Benchmarks and known limits are on
the [project website](https://omniwot.github.io/section-anything/), and you can try the free mode in the browser on
the [demo Space](https://huggingface.co/spaces/Omniwot/section-anything).

## Modes and costs

The default mode, `free`, needs no API key, account or plan. It takes the outline from the PDF's bookmarks or its
printed table of contents, then finds the other headings with typography and numbering rules. It runs on your
machine and sends nothing anywhere.

The other modes add a language model that decides which lines are headings and at what level:

- `quick`: a small model checks the heading lines the rules propose and sets their levels. It sees only those
  lines, each with a 70-character peek at the next line.
- `standard`: a model reads every line, with font hints, so the document's text is sent.
- `auto`: `free` first, then `quick` when free mode is unsure of its headings.
- `local:<ollama model>`: `quick` with a local [Ollama](https://ollama.com) model. No key and no cost; I have not
  measured how well it does.

`quick`, `standard` and `auto` need your own API key from a model provider. Section Anything has no account or
paid plan. The default model is OpenAI's `gpt-6-luna`; Claude models and other OpenAI-compatible endpoints also
work (see the
[library README](https://github.com/Omniwot/section-anything/tree/main/packages/section-anything#modes)). Without
a key, these modes raise an error before any model call.

You pay the provider for the tokens. Each document has a cost cap, $0.50 by default
(`section_kwargs={"max_usd": ...}`), checked against an estimate before any call. A document over the cap drops to
a cheaper mode, or is skipped with a warning if you set `over_budget="fail"`, and each Document's
`document_cost_usd` records what its document cost. One measured example: `standard` with `gpt-6-luna` cost $0.16
per 1,000 pages on 98 READoc arXiv papers and 100 GitHub READMEs (October 2026).

## When to use it

Haystack's `PyPDFToDocument` and `PDFMinerToDocument` return one Document per file, with pages separated by form
feeds, and leave splitting to `DocumentSplitter` (by words, sentences, passages, pages and more). They are the
simpler choice when you need a PDF's text and size-based chunks or pages are the units you want. Use
`SectionAnythingConverter` when the units should be the document's own sections, as in long PDFs with headings
(papers, theses, manuals, long reports), and each Document should say which heading and pages it came from. It
reads the PDF's text layer and keeps tables and figures as plain text, so for scanned PDFs, or when tables and
figures need structure, a layout or OCR converter such as the Docling integration is the better fit.

## Installation

```bash
pip install section-anything-haystack
# for Claude models in the model modes:
pip install "section-anything[anthropic]"
```

It needs Python 3.11 or newer and `haystack-ai` 2.20 or newer, 3.x included.

## Usage

### Components

This integration introduces one component, `SectionAnythingConverter`. It takes PDF file paths or `ByteStream`
objects and returns one `Document` per section, from its heading to the next heading, reflowed into paragraphs
with running headers and footers removed.

Its main parameters:

- `mode`: `"free"` (default) or one of the model modes above.
- `chunk`: `False` (default) for whole sections. `True`, or options such as `{"max_chars": 1500}`, splits long
  sections at paragraph breaks, then sentence ends, and starts each chunk's text with its heading path.
- `include_heading`: start each Document with its heading as a Markdown line (default `True`).
- `api_key`: for the model modes, a `Secret` such as `Secret.from_env_var("SECTIONANY_API_KEY")`, so the key is
  never written into a saved pipeline. With `None`, the library reads its own environment variables.
- `section_kwargs`: other library options, such as `model`, `max_usd` and `over_budget`.

### Use the converter on its own

```python
from haystack_integrations.components.converters.section_anything import SectionAnythingConverter

converter = SectionAnythingConverter()  # mode="free": rules only, no model, no API key, $0
documents = converter.run(sources=["paper.pdf"])["documents"]  # file paths or ByteStreams

for doc in documents:
    print(doc.meta["section_index"], doc.meta["heading_path"], "| pages", doc.meta["page_start"], "-", doc.meta["page_end"])

print(documents[3].content[:300])
```

With the paper *Visual Instruction Tuning* ([arXiv:2304.08485](https://arxiv.org/abs/2304.08485), CC BY 4.0) saved
as `paper.pdf`, this prints one line per section, then the start of `documents[3]`:

```text
0 Visual Instruction Tuning | pages 1 - 1
1 Abstract | pages 1 - 1
2 1 Introduction | pages 1 - 2
3 2 Related Work | pages 2 - 2
4 3 GPT-assisted Visual Instruction Data Generation | pages 2 - 4
5 4 Visual Instruction Tuning | pages 4 - 4
6 4 Visual Instruction Tuning > 4.1 Architecture | pages 4 - 4
7 4 Visual Instruction Tuning > 4.2 Training | pages 4 - 5
...
18 F Prompts | pages 21 - 25
## 2 Related Work

Multimodal Instruction-following Agents. In computer vision, existing works that build ...
```

### Use it in an indexing pipeline

```python
from haystack import Pipeline
from haystack.components.retrievers.in_memory import InMemoryBM25Retriever
from haystack.components.writers import DocumentWriter
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.converters.section_anything import SectionAnythingConverter

store = InMemoryDocumentStore()
indexing = Pipeline()
indexing.add_component("converter", SectionAnythingConverter(chunk={"max_chars": 1500}))
indexing.add_component("writer", DocumentWriter(document_store=store))
indexing.connect("converter.documents", "writer.documents")
print(indexing.run({"converter": {"sources": ["paper.pdf"]}}))

retriever = InMemoryBM25Retriever(document_store=store)
for doc in retriever.run(query="How was the instruction-following data generated?", top_k=3)["documents"]:
    print(doc.meta["heading_path"], "| page", doc.meta["page_start"])
```

Every retrieved Document carries its heading path and pages, so an answer can say where its text came from. To
embed each section together with its place in the document, give the embedder
`meta_fields_to_embed=["heading_path"]`. Pipelines that use the converter save and load as YAML
(`Pipeline.dumps`, `Pipeline.loads`).

### Metadata

Metadata is flat (str, int, float or None), so any document store accepts it.

| Key | Meaning |
|---|---|
| `heading_path` | headings from the outermost section down to this one, joined with `" > "` |
| `title`, `number`, `level` | heading text, numbering as printed (`"3.1"` or `""`), 1 = top level |
| `page_start`, `page_end` | 1-based pages; `page_number` repeats `page_start` |
| `section_index` | position in the document's section list |
| `start`, `end` | character range in the library's extracted text |
| `mode`, `model`, `document_cost_usd` | how the document was sectioned and what the whole document cost |

With `chunk`, each chunk's metadata also has `chunk_index` and `lead_in`, and no `start` or `end`. All keys and
options are in the
[package README](https://github.com/Omniwot/section-anything/tree/main/packages/section-anything-haystack).

## What is tested

Only `free` mode is tested in CI. No test calls a model, so the model modes have no live test.

[CI](https://github.com/Omniwot/section-anything/blob/main/.github/workflows/ci.yml) runs the converter's tests on
every push to `main` and every pull request, on Python 3.11, with `haystack-ai` 2.20.0 (the lowest version the
package allows) and with the newest release (3.6.0 on 21 December 2026). The tests build small PDFs on the fly and
cover sections and metadata, ByteStreams, chunking, `run_async`, an indexing pipeline with
`InMemoryBM25Retriever`, and saving that pipeline as YAML. For the model modes they only check that a missing key,
a model with no known price or an unknown mode is refused before any call. The library's own CI runs `quick` and
`standard` end to end against a fake model.

I ran both examples on this page as written on 21 December 2026 (`section-anything-haystack` 0.1.1,
`section-anything` 0.1.24, `haystack-ai` 3.6.0, Python 3.11, free mode, no API key). I also tested the converter's
first release, 0.1.0, by hand on `haystack-ai` 2.20.0 and 3.5.0.

## License

`section-anything-haystack` is distributed under the terms of the
[Apache-2.0 license](https://github.com/Omniwot/section-anything/blob/main/packages/section-anything-haystack/LICENSE).
