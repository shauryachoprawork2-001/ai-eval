# Customer support agent

Answers questions, looks up orders in a database and hands over to a human when unsure.

## What it uses
| Part | Tool |
|---|---|
| API | FastAPI |
| Agent and tool calling | LangChain `create_agent` |
| Model | `openai/gpt-oss-20b` on Groq (any OpenAI-compatible API works) |
| Database | SQLite |
| Guardrails | Plain Python, plus per-customer tool scoping |
| Page | HTML and JavaScript |
| Tests | pytest with a fake model, plus an eval script |

## How a message flows
1. Guardrails block very long messages and obvious prompt injection.
2. "Talk to a human" opens a ticket without calling the model.
3. Otherwise the model picks tools: `list_my_orders`, `get_order`, `search_policy`, `escalate_to_human`.
4. If the model errors or loops, a ticket is opened instead.

## Run it (Python 3.10+)
    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env               # Windows: copy .env.example .env
    # put your key from https://console.groq.com/keys in .env
    uvicorn app.main:app --reload

Open http://127.0.0.1:8000. API docs are at /docs.

    python -m pytest                   # no key needed
    python -m evals.run_eval           # uses your key

## Try these (as Asha)
- Where is my order 1001?
- What is your return policy?
- I want a refund for order 1002
- Show me order 2001 (it is Ravi's, so it must not be shown)

## Limits
- Login is a dropdown with no password. It is for demos only.
- Sessions and chat history are in memory and vanish on restart.
- No rate limiting.
- The injection filter is simple pattern matching. Tool scoping is the real protection.
- Policy search is keyword matching.
- There is no screen for human agents to work on tickets.

## Good next steps
An agent dashboard for tickets, real login, RAG over longer policy documents, tracing (Langfuse or LangSmith), Docker and deployment.
