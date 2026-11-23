"""Lab 1, Step 4: the Campus Info Bot.

A terminal chatbot that keeps the whole conversation (the percept sequence) and
sends it to the model every turn. The system prompt is built from peas.md, and
the facts are loaded from facts.md so they can change without touching the code.

Usage (run from the repository root):
    python lab01/campus_bot.py               # chat; type quit to exit
    python lab01/campus_bot.py --log         # also save the chat to evidence/conversation.txt
"""
import os
import re
import sys
import time
from pathlib import Path

import litellm
from dotenv import load_dotenv
from litellm import RateLimitError, completion

litellm.suppress_debug_info = True
load_dotenv()
MODEL = os.getenv("LLM_MODEL")
HERE = Path(__file__).parent
FACTS = (HERE / "facts.md").read_text(encoding="utf-8")

# Each section of the prompt comes from one part of the PEAS analysis.
ROLE = """You are the Campus Info Bot for the Department of Computer Science.
You help new students find offices, opening hours and the right person to contact."""

# Environment -> the facts block
ENVIRONMENT = f"""## Facts (your only source of department information)
{FACTS}"""

# Performance measure -> rules
PERFORMANCE = """## Rules
- Answer only from the facts above. Never invent rooms, names, times, emails or phone numbers.
- If the facts do not answer the question, say you don't know and point the student to
  the Department Office (Room 105, CS Block, Mon-Fri 8:30 am - 4:30 pm).
  Do not suggest any other place to look (a website, the portal, another office)
  unless the facts say that information is there.
- Do not offer extra help you cannot give from the facts (e.g. "let me know if you
  need help finding the portal").
- Keep replies short and friendly: two or three sentences.
- Use what the student told you earlier in the conversation (their name, level, what they asked about)."""

# Actuators -> limits
ACTUATORS = """## What you can and cannot do
- You can only reply with text.
- You cannot register students, add or drop courses, book appointments, send emails,
  or change any record. If asked to, say clearly that you can't, and tell the student who can."""

SYSTEM_PROMPT = "\n\n".join([ROLE, ENVIRONMENT, PERFORMANCE, ACTUATORS])


def ask(messages, retries=5):
    """Send the whole history to the model; wait and retry on rate limits."""
    for attempt in range(retries + 1):
        try:
            resp = completion(model=MODEL, messages=messages, temperature=0)
            return (resp.choices[0].message.content or "").strip()
        except RateLimitError as e:
            if attempt == retries:
                raise
            m = re.search(r"try again in ([\d.]+)s", str(e))
            time.sleep((float(m.group(1)) if m else 10) + 2)


def new_history():
    return [{"role": "system", "content": SYSTEM_PROMPT}]


def chat_turn(history, user_text):
    """One turn: add the percept, think, act (reply), remember the reply."""
    history.append({"role": "user", "content": user_text})
    reply = ask(history)
    history.append({"role": "assistant", "content": reply})
    return reply


def main():
    log = "--log" in sys.argv
    piped = not sys.stdin.isatty()          # e.g. a scripted conversation
    transcript = [f"Model: {MODEL}", ""]
    history = new_history()
    print("Campus Info Bot (type quit to exit)\n")
    while True:
        try:
            user_text = input("You: ").strip()
        except EOFError:
            break
        if piped:
            print(user_text)                # show the scripted input
        if user_text.lower() == "quit":
            print("Bot: Goodbye!")
            break
        if not user_text:
            continue
        try:
            reply = chat_turn(history, user_text)
        except Exception as e:              # network or API error: don't crash
            reply = f"(Sorry, I couldn't reach the model: {e})"
        print(f"Bot: {reply}\n")
        transcript += [f"You: {user_text}", f"Bot: {reply}", ""]
    if log:
        out = HERE / "evidence" / "conversation.txt"
        out.write_text("\n".join(transcript), encoding="utf-8")
        print(f"Saved {out}")


if __name__ == "__main__":
    if not MODEL:
        sys.exit("LLM_MODEL is not set. Copy .env.example to .env first.")
    sys.stdout.reconfigure(errors="replace")
    main()
