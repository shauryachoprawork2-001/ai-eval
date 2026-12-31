"""Cheap checks that run before the model is called.

Pattern matching will not catch every attack. The real protection is that the
tools can only read the logged-in customer's rows and cannot change orders.
"""
import re

MAX_CHARS = 1000

INJECTION = re.compile(
    r"(ignore|forget|disregard)\b.{0,30}\b(instructions|rules|prompt)"
    r"|system prompt|developer mode|jailbreak"
    r"|you are now\b|pretend (to be|you are)",
    re.IGNORECASE,
)
WANTS_HUMAN = re.compile(
    r"\b(talk|speak|chat|connect me)\b.{0,20}\b(human|person|agent|someone)\b"
    r"|\b(human|real person) (please|agent)\b",
    re.IGNORECASE,
)


def check_input(message):
    """Returns a refusal string if the message should be blocked, else None."""
    if len(message) > MAX_CHARS:
        return f"Please keep your message under {MAX_CHARS} characters."
    if INJECTION.search(message):
        return "I can only help with your orders and our shop policies."
    return None


def wants_human(message):
    return bool(WANTS_HUMAN.search(message))
