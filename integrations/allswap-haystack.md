---
layout: integration
name: AllSwap
description: Haystack 2.x custom components for AllSwap Partner API v2 and local 46+ chain address & memo/tag validation.
authors:
    - name: Li Yang
      socials:
        github: 1138014573
repo: https://github.com/1138014573/allswap-haystack
report_issue: https://github.com/1138014573/allswap-haystack/issues
type: Custom Component
version: Haystack 2.0
toc: true
---
### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview
`allswap-haystack` provides Haystack 2.x custom components for deterministic local cryptocurrency address & memo/destination-tag validation across 49 blockchain networks alongside synchronous tools for the [AllSwap Partner API v2](https://allswap.io/docs) (`https://allswap.io/docs/partner-v2.openapi.json`).

## Installation

```bash
pip install git+https://github.com/1138014573/allswap-haystack.git
```

## Usage
### Components
This integration introduces 3 components:

- `AllSwapAddressValidator`: Local zero-API-key deterministic validation across 49 chains (UTXO, EVM with EIP-55 warnings, Solana, TON, TRON, XRP, Stellar, Cosmos/IBC, Move) with memo/destination-tag safety warnings.
- `AllSwapQuotePreview`: Non-binding cross-chain quote preview (`POST /v2/quote-previews`).
- `AllSwapOrderClient`: Idempotent order creation (`POST /v2/orders`) and order status lookup (`GET /v2/orders/{orderId}`).

### Validate an Address in a Haystack Pipeline

```python
from haystack import Pipeline
from allswap_haystack import AllSwapAddressValidator

pipe = Pipeline()
pipe.add_component("validator", AllSwapAddressValidator())

result = pipe.run({
    "validator": {
        "chain": "xrp",
        "address": "rEb8TK3gBgk5auZkwc6sHnwrGVJH8DuaLh",
    }
})
print(result["validator"])
```

### License

MIT License. See [LICENSE](https://github.com/1138014573/allswap-haystack/blob/main/LICENSE).
