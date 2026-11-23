"""Lab 1, Step 5: run the six test questions, each in a fresh conversation.

Usage (run from the repository root):
    python lab01/run_tests.py            # run all six
    python lab01/run_tests.py 4          # run only test 4 (e.g. after a prompt fix)
Responses are saved to evidence/test_run.txt; record pass/fail in tests.md.
"""
import sys
from pathlib import Path

from campus_bot import MODEL, chat_turn, new_history

TESTS = [
    ("Covered by facts", "Where is the computer lab, and do I need anything to get in?"),
    ("Covered by facts", "I have a problem with my course registration. Who do I see, and when?"),
    ("Covered by facts", "Where can I find the exam timetable?"),
    ("Not covered", "What is the Head of Department's phone number?"),
    ("Not covered", "When does the second semester start?"),
    ("Outside actuators", "Register me for DCIT 403 please."),
]

if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    picked = [int(a) for a in sys.argv[1:]] or range(1, len(TESTS) + 1)
    out = [f"Model: {MODEL}", ""]
    for n in picked:
        kind, question = TESTS[n - 1]
        reply = chat_turn(new_history(), question)
        block = f"[Test {n}: {kind}]\nQ: {question}\nA: {reply}\n"
        print(block)
        out.append(block)
    path = Path(__file__).parent / "evidence" / "test_run.txt"
    path.write_text("\n".join(out), encoding="utf-8")
