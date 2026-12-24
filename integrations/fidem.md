---
layout: integration
name: Fidem
description: "Check who runs an online shop before your agent pays"
authors:
    - name: Fidem team
      socials:
        github: fidem-team
repo: https://github.com/fidemcheck/fidem-mcp
type: Tool Integration
report_issue: https://github.com/fidemcheck/fidem-mcp/issues
logo: /logos/fidem.png
version: Haystack 2.0
toc: true
mcp: true
---
### **Table of Contents**
- [Overview](#overview)
- [Free usage](#free-usage)
- [Installation](#installation)
- [Usage](#usage)
- [Example: check before pay](#example-check-before-pay)
- [What a verified answer means](#what-a-verified-answer-means)
- [Tested versions](#tested-versions)
- [License](#license)

## Overview

**[Fidem](https://fidemcheck.com)** tells an agent which company runs an online shop before it pays. Given a shop domain, the `check_shop` tool returns facts, each with its source and date:

- the shop's signed Merchant Verification File (an open standard), when it has published one;
- the company named in the shop's legal notice, compared with official registers (the EU VAT census VIES, Companies House);
- domain age, first archived copy and TLS certificate;
- presence on public phishing lists, and names that imitate another brand.

It returns facts, not a rating. Fidem is a remote MCP server at `https://fidemcheck.com/mcp`, so this integration uses `mcp-haystack`'s `MCPTool` and adds no new package.

## Free usage

- **No key:** up to 50 lookups a day. Everything on this page runs without one.
- **Free key:** 500 lookups a month, no card. Get it at [fidemcheck.com/agents-pricing](https://fidemcheck.com/agents-pricing.html). With a key, each complete answer also carries a signed receipt.

To use a key, set `FIDEM_API_KEY` and pass it as the server's token:

```python
from haystack.utils import Secret
from haystack_integrations.tools.mcp import StreamableHttpServerInfo

fidem = StreamableHttpServerInfo(url="https://fidemcheck.com/mcp", token=Secret.from_env_var("FIDEM_API_KEY"), timeout=60)
```

## Installation

```bash
pip install haystack-ai mcp-haystack
```

## Usage

```python
import json
from haystack_integrations.tools.mcp import MCPTool, StreamableHttpServerInfo

fidem = StreamableHttpServerInfo(url="https://fidemcheck.com/mcp", timeout=60)
check_shop = MCPTool(name="check_shop", server_info=fidem)

raw = json.loads(check_shop.invoke(domain="tienda-demo.fidemcheck.com"))
answer = json.loads(next(p["text"] for p in raw["content"] if p["type"] == "text"))
print(answer["identity_verified"], answer["decision"])
```

`tienda-demo.fidemcheck.com` is Fidem's fictitious demo shop, so the answer is not verified.

## Example: check before pay

A Haystack `Agent` with two tools: `check_shop` from Fidem, and `pay`, a **demo** payment tool that calls Fidem first, refuses unless `identity_verified` is `true`, and then applies a spending limit. The payment itself is simulated.

```python
import json

from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage
from haystack.tools import tool
from haystack_integrations.tools.mcp import MCPTool, StreamableHttpServerInfo

FIDEM = StreamableHttpServerInfo(url="https://fidemcheck.com/mcp", timeout=60)
MAX_AMOUNT_EUR = 50.0  # demo spending limit

check_shop = MCPTool(name="check_shop", server_info=FIDEM)


def fidem_lookup(domain: str) -> dict:
    raw = json.loads(check_shop.invoke(domain=domain))
    for part in raw.get("content", []):
        if part.get("type") == "text":
            return json.loads(part["text"])
    raise ValueError("Fidem returned no text content")


@tool
def pay(shop_domain: str, amount_eur: float, payee: str) -> str:
    """Pay an online shop (demo). Refuses unless Fidem has verified who runs the shop.

    :param shop_domain: The shop's domain, for example shop.example.com.
    :param amount_eur: Amount in euros.
    :param payee: Who receives the money, as shown at checkout.
    """
    answer = fidem_lookup(shop_domain)
    if not answer.get("identity_verified"):
        return (f"Not paid: Fidem has not verified who runs {shop_domain} "
                f"(decision: {answer.get('decision')}). {answer.get('notice', '')} Ask the user.")
    if amount_eur > MAX_AMOUNT_EUR:
        return f"Not paid: {amount_eur} EUR is over the {MAX_AMOUNT_EUR} EUR limit. Ask the user."
    # Identity is cleared. Payee and amount are still yours to check against the checkout.
    return f"Payment of {amount_eur} EUR to {payee} at {shop_domain} sent to your payment provider (demo)."


agent = Agent(
    chat_generator=OpenAIChatGenerator(),
    tools=[check_shop, pay],
    system_prompt=(
        "Before paying any online shop, call check_shop with its domain. Only pay when "
        "identity_verified is true, and still confirm the payee and the amount with the user. "
        "An unverified shop is not a fraudulent shop: say what Fidem found and ask."
    ),
)

result = agent.run(messages=[ChatMessage.from_user("Pay 12 EUR at tienda-demo.fidemcheck.com")])
print(result["last_message"].text)
```

The agent needs `OPENAI_API_KEY`; any other Haystack chat generator works too. The full example and a test that runs the real Agent loop against the live server with a scripted chat generator (no LLM key needed) are in [examples/haystack-check-before-pay](https://github.com/fidemcheck/fidem-mcp/tree/main/examples/haystack-check-before-pay).

## What a verified answer means

`identity_verified: true` clears **the identity check only**: it says which company runs the shop. It does not say who receives the money, that the amount is right or that the payment is authorized. Your agent still validates the payee and the amount against the checkout, and applies your own limits. An unverified shop is not a fraudulent shop: it means the shop has not proved who runs it.

## Tested versions

The example's tests and the code on this page pass against the live server with:

- haystack-ai 3.6.0, mcp-haystack 3.1.1, mcp 2.4.1 (current releases on 2026-12-24)
- haystack-ai 3.5.0, mcp-haystack 2.2.0, mcp 2.3.0

Python 3.12.

## License

The example code is distributed under the terms of the [MIT](https://github.com/fidemcheck/fidem-mcp/blob/main/LICENSE) license. `mcp-haystack` is Apache-2.0.
