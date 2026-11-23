"""Lab 1, Step 2: your first LLM call.

Usage (run from the repository root):
    python lab01/hello_llm.py                 # one call at temperature 0
    python lab01/hello_llm.py --compare       # 3 runs at temperature 0, 3 at 1;
                                              # saves evidence/temperature_runs.md
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from litellm import completion

load_dotenv()
MODEL = os.getenv("LLM_MODEL")
QUESTION = "In one sentence, what is an intelligent agent?"


def ask(temperature=0):
    resp = completion(
        model=MODEL,                                            # 1. the model
        messages=[                                              # 2. the messages
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": QUESTION},
        ],
        temperature=temperature,                                # 3. the settings
    )
    return resp.choices[0].message.content, resp.usage


if __name__ == "__main__":
    if not MODEL:
        sys.exit("LLM_MODEL is not set. Copy .env.example to .env first.")
    sys.stdout.reconfigure(errors="replace")

    if "--compare" not in sys.argv:
        answer, usage = ask()
        print(answer)
        print(usage)
        sys.exit()

    lines = ["# Lab 1 Step 2: temperature 0 vs temperature 1", "",
             f"Model: `{MODEL}`", "", f"Question: {QUESTION}", "",
             "| Run | Temperature | Answer | Prompt tokens | Completion tokens |",
             "|---|---|---|---|---|"]
    for temp in (0, 1):
        for run in range(1, 4):
            answer, usage = ask(temp)
            answer = (answer or "").replace("\n", " ").replace("|", "/")
            print(f"[T={temp} run {run}] {answer}\n  {usage}")
            lines.append(f"| {run} | {temp} | {answer} | {usage.prompt_tokens} | "
                         f"{usage.completion_tokens} |")
    out = Path(__file__).parent / "evidence" / "temperature_runs.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved {out}")
