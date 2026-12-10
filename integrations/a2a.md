---
layout: integration
name: A2A
description: Call remote agents over the A2A (Agent2Agent) protocol as tools of a Haystack Agent
authors:
    - name: mykytanetipa
      socials:
        github: mykytanetipa
    - name: deepset
      socials:
        github: deepset-ai
        twitter: haystack_ai
        linkedin: https://www.linkedin.com/company/deepset-ai/
pypi: https://pypi.org/project/a2a-haystack
repo: https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/a2a
type: Tool Integration
report_issue: https://github.com/deepset-ai/haystack-core-integrations/issues
logo: /logos/a2a.png
version: Haystack 3.0
toc: true
---

[![PyPI - Version](https://img.shields.io/pypi/v/a2a-haystack.svg)](https://pypi.org/project/a2a-haystack)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/a2a-haystack.svg)](https://pypi.org/project/a2a-haystack)
[![test](https://github.com/deepset-ai/haystack-core-integrations/actions/workflows/a2a.yml/badge.svg)](https://github.com/deepset-ai/haystack-core-integrations/actions/workflows/a2a.yml)

-----

### **Table of Contents**
- [Overview](#overview)
- [Installation](#installation)
- [Usage](#usage)
- [License](#license)

## Overview

[A2A (Agent2Agent)](https://a2a-protocol.org) is an open protocol that lets agents talk to each other, whichever
framework they are built with and whoever runs them. Each A2A agent publishes an Agent Card that describes what it can
do, and other agents send it messages over HTTP.

The `a2a-haystack` integration lets a Haystack [`Agent`](https://docs.haystack.deepset.ai/docs/agent) delegate work to
remote A2A agents. It wraps each remote agent as a Haystack [`Tool`](https://docs.haystack.deepset.ai/docs/tool) and
describes the tool with the skills from the Agent Card, so the LLM knows when to call it. When a remote agent asks a
question, the LLM or the user can answer it, in the same run or a later one. The integration is built on the
[A2A Python SDK](https://github.com/a2aproject/a2a-python).

To serve a Haystack pipeline or Agent over A2A, use [Hayhooks](https://deepset-ai.github.io/hayhooks/features/a2a-support/).

## Installation

```bash
pip install a2a-haystack
```

## Usage

### Components

This integration introduces the following:

- `A2ATool`: A Haystack `Tool` that sends messages to one remote A2A agent. It loads the Agent Card in `warm_up()` and
  takes its description from the card. The LLM passes a `message` and, to answer a question from the remote agent, the
  `task_id` that came with the question.
- `A2AToolset`: A Haystack [`Toolset`](https://docs.haystack.deepset.ai/docs/toolset) with one `A2ATool` for each remote
  agent.
- `A2AInputRequest`: A question from a remote agent, passed to an `input_handler` that answers it in place of the LLM.

### Start the example agents

The snippets on this page call two example agents from the integration's repository. They follow fixed rules, so they
need no LLM of their own: a flights agent asks for a seat preference before it books a flight, and a hotels agent asks
for approval of the charge before it books a hotel.

```bash
git clone https://github.com/deepset-ai/haystack-core-integrations.git
cd haystack-core-integrations/integrations/a2a
pip install a2a-haystack "a2a-sdk[http-server]" uvicorn
python examples/common.py
# >> Serving the flights and hotels agents at http://127.0.0.1:9999
```

To call your own agent, pass its base URL, or the full URL of its Agent Card, such as
`https://agent.example.com/.well-known/agent-card.json`.

### Call a remote agent directly

Invoke the tool to see what the LLM gets:

```python
from haystack_integrations.tools.a2a import A2ATool

flights = A2ATool(name="flights", url="http://127.0.0.1:9999/flights")

# Loads the Agent Card. Without a `description`, the tool takes its description from the card.
flights.warm_up()
print(flights.description)
# >> Flights Agent: Books flights and answers baggage questions. Send one request per passenger.
# >> Skills:
# >> - Book a flight: Books a flight for one passenger. Asks for the seat preference before it confirms.
# >> - Baggage rules: Tells the baggage allowance.

result = flights.invoke(message="What is the baggage allowance?")
print(result["reply"])
# >> Every ticket includes one 23 kg checked bag and one cabin bag.
```

### Use with a Haystack Agent

`A2AToolset` creates one tool per remote agent, named by its key. Each tool keeps its remote conversation in the Agent's
[State](https://docs.haystack.deepset.ai/docs/state), so add `state_schema()` to the Agent:

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from haystack_integrations.tools.a2a import A2AToolset

# Requires the OPENAI_API_KEY environment variable
remote = A2AToolset(agents={"flights": "http://127.0.0.1:9999/flights", "hotels": "http://127.0.0.1:9999/hotels"})
agent = Agent(chat_generator=OpenAIChatGenerator(), tools=remote, state_schema=remote.state_schema())

question = "What is the baggage allowance on a flight to Rome, and which hotel do you suggest there?"
result = agent.run(messages=[ChatMessage.from_user(question)])
print(result["last_message"].text)
# >> Flights to Rome include **one 23 kg checked bag** and **one cabin bag** per ticket.
# >>
# >> For lodging, I suggest **Hotel Roma** in the city centre at **EUR 120 per night**.
```

For a single remote agent, pass `tools=[flights]` and `state_schema=flights.state_schema()` with an `A2ATool`.

### Answer questions from the remote agent

When a remote agent needs more input, its task pauses, and the LLM gets the question as the tool result together with
the `task_id` to answer it:

```text
For the request 'Book a flight for Alice from Berlin to Rome on December 3.': window or aisle seat?

(flights is waiting for this answer. To answer, call flights again with task_id "b6c3e8da-6b3c-4fc7-9b0f-0e4fb0214f6b".)
```

The tool keeps the waiting tasks in the Agent's State under `a2a_<tool name>`, and the Agent returns that key in its
result. To answer in a later run, pass it back with the messages:

```python
from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from haystack_integrations.tools.a2a import A2ATool

# Requires the OPENAI_API_KEY environment variable
flights = A2ATool(name="flights", url="http://127.0.0.1:9999/flights")
agent = Agent(chat_generator=OpenAIChatGenerator(), tools=[flights], state_schema=flights.state_schema())

result = agent.run(messages=[ChatMessage.from_user("Book a flight from Berlin to Rome on December 3 for Alice.")])
print(result["last_message"].text)
# >> Would Alice prefer a window or aisle seat?

result = agent.run(
    messages=[*result["messages"], ChatMessage.from_user("Aisle")],
    a2a_flights=result["a2a_flights"],
)
print(result["last_message"].text)
# >> Booked Alice’s flight from Berlin to Rome on December 3 with an aisle seat.
# >>
# >> Confirmation: **FL-B6C3**
```

A call without `task_id` starts a new request, so the LLM can start something new while a question waits. The Agent
runs calls to the same remote agent one after another, and calls to different remote agents in parallel.

### Let the user answer

Some answers, such as the approval of a payment, must come from the user and not from the LLM. Pass an `input_handler`: the
tool calls it while the remote task waits, sends the answer to the same task, and the LLM sees only the final result.
The handler gets an `A2AInputRequest` and the `hook_context` of the Agent run, and returns the answer, or `None` to
cancel the remote task. It can also be an async function.

```python
from typing import Any

from haystack.components.agents import Agent
from haystack.components.generators.chat import OpenAIChatGenerator
from haystack.dataclasses import ChatMessage

from haystack_integrations.tools.a2a import A2AInputRequest, A2ATool


def ask_user(request: A2AInputRequest, hook_context: dict[str, Any]) -> str | None:
    print(f"{hook_context['user']}, the hotels agent asks: {request.text}")
    return input("Your answer (leave empty to cancel): ").strip() or None


# Requires the OPENAI_API_KEY environment variable
hotels = A2ATool(name="hotels", url="http://127.0.0.1:9999/hotels", input_handler=ask_user)
agent = Agent(
    chat_generator=OpenAIChatGenerator(),
    tools=[hotels],
    # The example agents follow fixed rules, so the LLM must not rephrase the request
    system_prompt="Pass the user's request to the hotels tool as it is.",
    state_schema=hotels.state_schema(),
)

result = agent.run(messages=[ChatMessage.from_user("Book Hotel Roma for two nights.")], hook_context={"user": "Alice"})
# >> Alice, the hotels agent asks: Hotel Roma, 2 nights. Approve the charge of EUR 240? (yes/no)
# >> Your answer (leave empty to cancel): yes
print(result["last_message"].text)
# >> Hotel Roma is booked for 2 nights. Confirmation: HT-8391.
```

When the remote agent asks for structured input with a JSON Schema, `request.schema` holds the schema and the handler
can return a JSON value.

### Authentication and configuration

Pass credentials as headers, with `Secret` for sensitive values. The tool sends headers only to the origin of its URL.
In `A2AToolset`, headers are set per agent, so a credential goes only to its own agent:

```python
from haystack.utils import Secret

from haystack_integrations.tools.a2a import A2AToolset

remote = A2AToolset(
    agents={"travel_planner": "https://travel.example.com", "weather": "https://weather.example.com"},
    headers={"travel_planner": {"X-API-Key": Secret.from_env_var("TRAVEL_API_KEY")}},
)
```

Other options:

- `connection_timeout` (default `30.0`): seconds for connecting to the remote agent and loading its Agent Card.
- `invocation_timeout` (default `300.0`): seconds for one exchange with the remote agent. When the time runs out, the
  tool cancels the remote task. Time spent in `input_handler` is not counted.
- `eager_connect` (default `False`): load the Agent Card when the tool is created instead of in `warm_up()`.
- `description` (`A2ATool` only): a description for the LLM to use in place of the one from the Agent Card.

A failed, rejected, cancelled, or timed-out remote task is returned to the LLM as the tool result, so the LLM can react
to it. When `Agent.run_async()` is cancelled during a call, the tool cancels the remote task.

`A2ATool` and `A2AToolset` are serializable, so pipelines that use them can be saved to and loaded from YAML. To
serialize an `input_handler`, it must be an importable function, and loading the pipeline must allow its module, for
example with `Pipeline.loads(..., allowed_modules=["my_app.*"])`.

For all parameters, see the [API reference](https://docs.haystack.deepset.ai/reference/integrations-a2a). More examples
are in the [examples directory](https://github.com/deepset-ai/haystack-core-integrations/tree/main/integrations/a2a/examples).

## License

`a2a-haystack` is distributed under the terms of the [Apache-2.0](https://spdx.org/licenses/Apache-2.0.html) license.
