"""Lab 3, Step 1: native function calling (no MCP yet).

The model gets check_stock described as a JSON schema in the `tools` argument.
Instead of writing "Action: ..." text (Lab 2), it replies with a structured
tool_calls field; our code runs the function and sends the result back as a
"tool" message.

Usage (run from inside lab03/):
    python function_calling.py
    python function_calling.py "Do we have ibuprofen?"
"""
import csv
import json
import os
import sys
import warnings
from pathlib import Path

from dotenv import load_dotenv
from litellm import completion

# LiteLLM's model_dump() prints harmless Pydantic serializer warnings.
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")
load_dotenv()
MODEL = os.getenv("LLM_MODEL")
DATA = Path(__file__).parent / "data" / "pharmacy_stock.csv"


def check_stock(item: str, strength: str = "") -> list[dict]:
    """Return stock rows whose item name contains item (and strength, if given)."""
    with open(DATA, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if item.lower() in r["item"].lower()]
    if strength:
        rows = [r for r in rows if strength.lower() in r["strength"].lower()]
    return rows


TOOLS = {"check_stock": check_stock}
tool_schemas = [{
    "type": "function",
    "function": {
        "name": "check_stock",
        "description": ("Look up a medicine in the pharmacy's stock. Returns matching rows "
                        "with item, strength, form, quantity (packs in stock), "
                        "unit_price_ghs and expiry_date. An empty list means not stocked."),
        "parameters": {
            "type": "object",
            "properties": {
                "item": {"type": "string",
                         "description": "Medicine name, e.g. amoxicillin"},
                "strength": {"type": "string",
                             "description": "Optional strength, e.g. 500mg"},
            },
            "required": ["item"],
        },
    },
}]


def ask(question):
    messages = [
        {"role": "system", "content": "You are a stock assistant for a community pharmacy. "
                                      "Use the tools to answer; never guess stock levels."},
        {"role": "user", "content": question},
    ]
    print(f"user: {question}")
    resp = completion(model=MODEL, messages=messages, tools=tool_schemas, temperature=0)
    msg = resp.choices[0].message
    messages.append(msg.model_dump())
    for tc in msg.tool_calls or []:                     # the model's decision (action)
        args = json.loads(tc.function.arguments)
        print(f"assistant: tool_calls=[{tc.function.name}({args})]")
        result = TOOLS[tc.function.name](**args)        # our code runs the tool
        print(f"tool: {json.dumps(result)}")            # the percept
        messages.append({"role": "tool", "tool_call_id": tc.id,
                         "content": json.dumps(result)})
    if msg.tool_calls:
        resp = completion(model=MODEL, messages=messages, tools=tool_schemas, temperature=0)
    answer = resp.choices[0].message.content
    print(f"assistant: {answer}")
    return answer


if __name__ == "__main__":
    if not MODEL:
        sys.exit("LLM_MODEL is not set. Copy .env.example to .env first.")
    sys.stdout.reconfigure(errors="replace")
    ask(" ".join(sys.argv[1:]) or "Do we have amoxicillin 500mg?")
