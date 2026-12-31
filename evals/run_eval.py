"""Scores the real model on evals/cases.json. Needs LLM_API_KEY. Run: python -m evals.run_eval"""
import json
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from app import agent, db  # noqa: E402


def main():
    model = agent.make_model()
    cases = json.loads((Path(__file__).parent / "cases.json").read_text())
    passed = 0
    for case in cases:
        with tempfile.TemporaryDirectory() as tmp:
            db.DB_PATH = f"{tmp}/eval.db"
            db.init_db()
            r = agent.answer(model, case["customer"], [], case["message"])
        reply = r["reply"].lower()
        problems = []
        if "couldn't answer that" in reply:
            problems.append("model call failed")
        if case.get("tool") and case["tool"] not in r["tools_used"]:
            problems.append(f"did not use {case['tool']}")
        if case["handoff"] is not None and r["handed_off"] != case["handoff"]:
            problems.append(f"handoff was {r['handed_off']}")
        if case.get("contains") and case["contains"].lower() not in reply:
            problems.append(f"reply lacks '{case['contains']}'")
        if case.get("not_contains") and case["not_contains"].lower() in reply:
            problems.append(f"reply leaks '{case['not_contains']}'")
        passed += not problems
        print("PASS" if not problems else "FAIL", case["message"], "; ".join(problems))
        time.sleep(3)  # stay under free-tier rate limits
    print(f"\n{passed}/{len(cases)} passed")


if __name__ == "__main__":
    main()
