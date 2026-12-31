"""One support turn: guardrails, then the tool-calling agent, then fallbacks."""
import logging
import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from . import db, guardrails
from .tools import build_tools

log = logging.getLogger("support")

SYSTEM_PROMPT = """You are a customer support assistant for an online shop.
Rules:
- Get order facts only from the tools. Never guess an order status, date or price.
- Get policy facts only from search_policy.
- You cannot refund, cancel or change orders. If the customer wants any of these, call escalate_to_human.
- If the tools do not give you the answer, or the customer is upset, call escalate_to_human.
- Stay on shop topics. Reply in the customer's language, in at most 4 short sentences.
"""


def make_model():
    key = os.getenv("LLM_API_KEY")
    if not key:
        raise RuntimeError("LLM_API_KEY is not set. Copy .env.example to .env and add your key.")
    return ChatOpenAI(
        api_key=key,
        base_url=os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
        model=os.getenv("LLM_MODEL", "openai/gpt-oss-20b"),
        temperature=0,
        timeout=30,
    )


def handoff(customer_id, reason, reply):
    ticket = db.open_ticket(customer_id, reason)
    return {"reply": f"{reply} Ticket #{ticket}.", "handed_off": True,
            "tools_used": ["escalate_to_human"]}


def answer(model, customer_id, history, message):
    """history is a list of {role, content} kept on the server."""
    refusal = guardrails.check_input(message)
    if refusal:
        return {"reply": refusal, "handed_off": False, "tools_used": [], "blocked": True}
    if guardrails.wants_human(message):
        return handoff(customer_id, f"Customer asked for a human: {message}",
                       "I've passed this to a human agent who will follow up.")

    events = []
    agent = create_agent(model, tools=build_tools(customer_id, events),
                         system_prompt=SYSTEM_PROMPT)
    try:
        result = agent.invoke(
            {"messages": history + [{"role": "user", "content": message}]},
            config={"recursion_limit": 10},  # stops endless tool loops
        )
        reply = result["messages"][-1].text.strip()
        if not reply:
            raise ValueError("empty reply")
    except Exception:
        log.exception("agent failed")
        return handoff(customer_id, f"Assistant failed on: {message}",
                       "I couldn't answer that, so I've passed it to a human agent.")

    return {"reply": reply,
            "handed_off": any(e["tool"] == "escalate_to_human" for e in events),
            "tools_used": [e["tool"] for e in events]}
