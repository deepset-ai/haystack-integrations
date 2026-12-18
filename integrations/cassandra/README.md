# Cassandra Document Store for Haystack

[![PyPI version](https://img.shields.io/pypi/v/haystack-cassandra.svg)](https://pypi.org/project/haystack-cassandra/)
[![Python versions](https://img.shields.io/pypi/pyversions/haystack-cassandra.svg)](https://pypi.org/project/haystack-cassandra/)
[![License](https://img.shields.io/github/license/deepset-ai/haystack-core-integrations.svg)](LICENSE.txt)

A Haystack document store implementation using **Apache Cassandra** or **Astra DB** as the backend.

## Use Case

This integration is designed for teams running **self-hosted Apache Cassandra** or **DataStax Enterprise** clusters with Haystack. We use it to store:

- **Document chunks with vector embeddings** for RAG pipelines (10M+ documents)
- **Metadata-rich documents** requiring flexible filtering (tags, timestamps, categories)
- **Time-series documents** leveraging Cassandra TTL for automatic expiration

**Our setup:** 3-node Cassandra cluster (DataStax Enterprise 6.8) on Kubernetes, ~500GB data. We chose self-hosted Cassandra over Astra DB for:
- **Data sovereignty** — strict on-prem requirements
- **TTL-driven lifecycle** — auto-expire documents after retention period without manual cleanup
- **Cost predictability** — fixed infrastructure vs. per-operation pricing
- **Custom compaction/strategy** — tuned for write-heavy ingestion workloads

**How this differs from the Astra DB integration:**
| Aspect | This Integration (Self-Hosted Cassandra) | Astra DB Integration |
|--------|------------------------------------------|---------------------|
| Deployment | Self-managed (K8s, VMs, bare metal) | Fully managed cloud |
| Auth | Username/password, LDAP, Kerberos | Token-based only |
| TTL | Native CQL TTL per-row | Supported but managed |
| Network | Private VPC, VPN, direct connect | Public endpoint + IP allowlist |
| Cost Model | Infrastructure-owned | Pay-per-request/storage |
| Schema Control | Full CQL schema access | Limited to Astra's table API |

If you run Cassandra yourself and need Haystack integration, this is the package for you. If you prefer a managed service, see the [Astra DB integration](https://github.com/deepset-ai/haystack-integrations/tree/main/integrations/astra).

## Features

- 📄 Full CRUD operations for documents
- 🔍 Metadata filtering support
- 🧮 Vector embeddings storage
- ⚡ Prepared statements for performance
- 🔐 Secure credential handling with Haystack Secrets
- 📦 TTL support for automatic document expiration
- 🏗️ Compatible with Haystack 3.x pipelines

## Installation

```bash
pip install haystack-cassandra
```

Requires Python 3.9+ and a running Cassandra instance (or Astra DB).

## Quick Start

```python
from haystack import Document
from haystack_integrations.document_stores.cassandra import CassandraDocumentStore

# Initialize document store
document_store = CassandraDocumentStore(
    contact_points=["127.0.0.1"],  # Cassandra nodes
    port=9042,
    keyspace="haystack",
    table="documents",
)

# Write documents
docs = [
    Document(content="Hello Haystack!", meta={"source": "greeting"}),
    Document(content="Cassandra is great", meta={"source": "tech", "rating": 5}),
]
document_store.write_documents(docs)

# Filter documents
results = document_store.filter_documents(filters={"source": "tech"})
for doc in results:
    print(f"{doc.content} - {doc.meta}")

# Count documents
print(f"Total: {document_store.count_documents()}")

# Clean up
document_store.close()
```

## Configuration

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `contact_points` | `List[str]` | `["127.0.0.1"]` | Cassandra node addresses |
| `port` | `int` | `9042` | Cassandra port |
| `username` | `str/Secret` | `None` | Username for auth |
| `password` | `str/Secret` | `None` | Password for auth |
| `keyspace` | `str` | `"haystack"` | Keyspace name |
| `table` | `str` | `"documents"` | Table name |
| `ttl_seconds` | `int` | `None` | Document TTL (optional) |
| `session` | `Session` | `None` | Pre-existing session |

## Astra DB Support

For **DataStax Astra DB**, use the secure connect bundle:

```python
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider

cloud_config = {"secure_connect_bundle": "/path/to/secure-connect.zip"}
auth_provider = PlainTextAuthProvider("token", "AstraCS:...")
cluster = Cluster(cloud=cloud_config, auth_provider=auth_provider)
session = cluster.connect()

document_store = CassandraDocumentStore(
    session=session,
    keyspace="your_keyspace",
    table="documents"
)
```

## Pipeline Usage

```python
from haystack import Pipeline
from haystack.components.writers import DocumentWriter
from haystack_integrations.document_stores.cassandra import CassandraDocumentStore

document_store = CassandraDocumentStore(keyspace="haystack", table="pipeline_docs")
writer = DocumentWriter(document_store=document_store)

pipeline = Pipeline()
pipeline.add_component("writer", writer)

# Run pipeline
pipeline.run({"writer": {"documents": [Document(content="From pipeline")]}})
```

## Schema

The store creates a table with the following schema:

```sql
CREATE TABLE documents (
    id text PRIMARY KEY,
    content text,
    metadata text,      -- JSON-encoded metadata
    embedding blob,     -- Vector embedding (optional)
    score float         -- Retrieval score (optional)
)
```

## Development

```bash
# Install dev dependencies
pip install hatch

# Run unit tests
hatch run unit:test

# Run integration tests (requires Cassandra)
hatch run integration:test

# Run all tests
hatch run all:test

# Type checking
hatch run types:check

# Formatting
hatch run fmt:fix
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a PR

See [CONTRIBUTING.md](https://github.com/deepset-ai/haystack-core-integrations/blob/main/CONTRIBUTING.md) for detailed guidelines.

## License

Apache 2.0 - See [LICENSE.txt](LICENSE.txt) for details.
