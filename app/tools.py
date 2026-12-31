"""Tools the agent can call.

They are built per request with the logged-in customer's id baked in, so the
model has no way to ask for another customer's data.
"""
import json
import re
from pathlib import Path

from langchain_core.tools import tool

from . import db

POLICIES = [s.strip() for s in
            (Path(__file__).parent / "policies.md").read_text().split("## ") if s.strip()]


def find_policy(question):
    """Simple keyword search. Swap in vector search when the documents grow."""
    words = {w for w in re.findall(r"[a-z]{4,}", question.lower())}
    scored = []
    for section in POLICIES:
        text = set(re.findall(r"[a-z]{4,}", section.lower()))
        title = set(re.findall(r"[a-z]{4,}", section.split("\n")[0].lower()))
        score = sum(any(w.startswith(t[:5]) for w in words) for t in title) * 3 + len(words & text)
        if score:
            scored.append((score, section))
    return [s for _, s in sorted(scored, reverse=True)[:2]]


def build_tools(customer_id, events):
    """events collects what happened, for the API response and tests."""

    @tool
    def list_my_orders() -> str:
        """List all orders of the logged-in customer."""
        events.append({"tool": "list_my_orders"})
        return json.dumps(db.orders_for(customer_id))

    @tool
    def get_order(order_id: int) -> str:
        """Get the status and details of one order by its order number."""
        events.append({"tool": "get_order", "order_id": order_id})
        order = db.order_for(customer_id, order_id)
        return json.dumps(order) if order else "No such order on this account."

    @tool
    def search_policy(question: str) -> str:
        """Look up shop policy on delivery, returns, refunds, cancellation or warranty."""
        events.append({"tool": "search_policy"})
        found = find_policy(question)
        return "\n\n".join(found) if found else "No policy found. Hand over to a human."

    @tool
    def escalate_to_human(reason: str) -> str:
        """Hand the chat to a human. Use for refunds, cancellations, complaints, or when unsure."""
        ticket = db.open_ticket(customer_id, reason)
        events.append({"tool": "escalate_to_human", "ticket": ticket})
        return f"Ticket #{ticket} created. A human agent will follow up."

    return [list_my_orders, get_order, search_policy, escalate_to_human]
