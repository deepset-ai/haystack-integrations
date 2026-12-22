---
layout: integration
name: Section Anything
description: Split long PDFs into their real sections - one Document per section, with its heading path, pages and character span. The default mode runs locally and calls no model.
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

[Section Anything](https://github.com/Omniwot/section-anything) is an open-source Python library, a personal
project, that splits long PDFs into their real sections: every heading, its level, the pages it spans and the
text under it. This integration provides `SectionAnythingConverter`, which turns each PDF into **one Haystack
`Document` per section**, with the section's heading path, level, numbering, pages and character span in its
metadata.

The converter reads the PDF's text layer, so scanned PDFs need OCR first. Tables and figures are not structured:
their text stays in the section's text. Benchmarks and limits are on the
[project website](https://omniwot.github.io/section-anything/), and the free mode runs in the browser on the
[demo Space](https://huggingface.co/spaces/Omniwot/section-anything).

## Modes and costs

The default mode, `free`, needs no API key, account or plan. It takes the outline from the PDF's bookmarks or its
printed table of contents, then finds headings with typography and numbering rules. It runs locally, sends nothing
anywhere and costs nothing.

The model modes add a language model that decides which lines are headings and at what level:

- `quick`: the rules propose candidate heading lines, and a small model keeps the real ones and sets their levels.
  Only those lines, each with a 70-character peek at the next line, are sent to the model.
- `standard`: a model reads every line, with font hints, and marks where each section starts and ends. The
  document's text is sent to the model.
- `auto`: runs `free`, then `quick` only when free mode is unsure of its headings.
- `local:<ollama model>`: the `quick` check, answered by a local [Ollama](https://ollama.com) model. No key, nothing
  leaves the machine, no cost. Quality with local models has not been measured.

`quick`, `standard` and `auto` need an API key from a model provider; Section Anything itself has no account,
service or paid plan. The default model is OpenAI's `gpt-6-luna` (key in `OPENAI_API_KEY` or `SECTIONANY_API_KEY`).
Claude models go to Anthropic's API (`pip install "section-anything[anthropic]"`, key in `ANTHROPIC_API_KEY`), and
other OpenAI-compatible endpoints take a base URL, key, model and price. In the converter, pass the key as
`api_key=Secret.from_env_var("...")`. Without a key, these modes raise an error before any model call.

You pay the provider for the tokens used, at its prices. Each document has a cost cap, $0.50 by default
(`section_kwargs={"max_usd": ...}`). Before a model mode runs, its cost is estimated; a document over the cap is
downgraded (`standard` to `quick` to `free`), or skipped with a warning when `over_budget` is `"fail"`. A model with
no known price is refused before the PDF is read. The cap limits what the library sends; it is not a spending
limit on your provider account. Each Document's `document_cost_usd` says what its whole document cost. For one
measured example: `standard` with `gpt-6-luna` cost $0.16 per 1,000 pages on 98 READoc arXiv papers and 100 GitHub
READMEs (development documents, October 2026). Costs depend on the documents and the model; the
[library README](https://github.com/Omniwot/section-anything/tree/main/packages/section-anything#modes) has the
details.

## When to use it

Haystack's own `PyPDFToDocument` and `PDFMinerToDocument` return one Document per file, with pages separated by
form feeds, and leave splitting to `DocumentSplitter` (by words, sentences, passages, pages and more). They are the
simpler choice when you need a PDF's text and size-based chunks or pages are the units you want. Use
`SectionAnythingConverter` when the units should be the document's own sections, as in long PDFs with headings
(papers, theses, manuals, long reports), and each Document should carry its heading path and pages. For scanned
PDFs, or when tables and figures need structure, a layout or OCR converter such as the Docling integration fits
better.

## Installation

```bash
pip install section-anything-haystack
# for Claude models in the model modes:
pip install "section-anything[anthropic]"
```

Python 3.11 or newer; `haystack-ai` 2.20 or newer, 3.x included. CI tests 2.20.0, the lowest version allowed,
and the newest release (see [What is tested](#what-is-tested)).

## Usage

### Components

This integration introduces one component, `SectionAnythingConverter`. It converts PDF file paths and
`ByteStream` objects into one `Document` per section, from the section's heading to the next heading, reflowed
into paragraphs with running headers and footers removed.

Its main parameters:

- `mode`: `"free"` (default), `"quick"`, `"standard"`, `"auto"` (free, then quick when free is unsure) or
  `"local:<ollama model>"`.
- `chunk`: `False` (default) for whole sections. `True`, or a dict of options such as `{"max_chars": 1500}`, splits
  long sections on paragraph breaks, then sentence ends; each chunk's text then starts with its heading path.
- `include_heading`: start each Document with its heading as a Markdown line (default `True`).
- `api_key`: for the model modes, a `Secret` (for example `Secret.from_env_var("SECTIONANY_API_KEY")`), so the
  key is never written into a saved pipeline. Left as `None`, the library reads its own environment variables.
- `section_kwargs`: other library options, such as `model`, `max_usd` (the per-document cost cap) and
  `over_budget`.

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

Metadata is flat (str, int, float or None), so it works with every document store.

| Key | Meaning |
|---|---|
| `heading_path` | headings from the outermost section down to this one, joined with `" > "` |
| `title`, `number`, `level` | heading text, numbering as printed (`"3.1"` or `""`), 1 = top level |
| `page_start`, `page_end` | 1-based pages; `page_number` repeats `page_start` |
| `section_index` | position in the document's section list |
| `start`, `end` | character range in the library's extracted text |
| `mode`, `model`, `document_cost_usd` | how the document was sectioned and what the whole document cost |

With `chunk`, each chunk's metadata adds `chunk_index` and has no `start` or `end`.

The full list, and all options, are in the
[package README](https://github.com/Omniwot/section-anything/tree/main/packages/section-anything-haystack).

## What is tested

- **Where and on what.** The converter's tests run in [CI](https://github.com/Omniwot/section-anything/blob/main/.github/workflows/ci.yml)
  on every push to `main` and every pull request, on Python 3.11, in two jobs. One installs the newest `haystack-ai`
  the package allows (`>=2.20,<4`), so it tests the latest release at the time of each run: 3.6.0 in the run of
  21 December 2026. The other pins `haystack-ai==2.20.0`, the lowest version allowed. Both print the installed
  Haystack version in their logs.
- **Free mode only.** The tests run the converter in `free` mode on small PDFs generated at test time: one Document
  per section and its metadata, file paths and ByteStreams, sources that are skipped, chunks, `run_async`, a full
  indexing pipeline with `DocumentWriter` and `InMemoryBM25Retriever`, and saving and loading that pipeline as YAML.
- **No CI test calls a model.** A guard makes any attempt to create a model client fail. For the model modes, the
  converter's tests check only the setup: a missing API key, a model with no price and an unknown mode are refused
  before any call, and a key given as `Secret.from_env_var` is saved in a pipeline only as the variable's name. The
  library's own CI runs `quick` and `standard` end to end against a fake model, with no network, on Python 3.11 to
  3.13.
- **By hand.** The two examples on this page were run as written on 21 December 2026, with
  `section-anything-haystack` 0.1.1, `section-anything` 0.1.24 and `haystack-ai` 3.6.0 from PyPI, on Python 3.11,
  in free mode with no API key. Release 0.1.0 of the converter was also tested by hand on `haystack-ai` 2.20.0
  and 3.5.0.

## License

`section-anything-haystack` is distributed under the terms of the
[Apache-2.0 license](https://github.com/Omniwot/section-anything/blob/main/packages/section-anything-haystack/LICENSE).
