"""Lab 3, Step 3: an agent that discovers its tools from the MCP server.

The agent never imports the tool functions. It starts server.py over stdio, asks
it for its tool list, turns each tool into a function-calling schema and runs the
model's tool calls through session.call_tool().

Usage (run from inside lab03/):
    python client_agent.py                       # the six Step 5 questions
    python client_agent.py "Do we have amoxicillin 500mg?"
The six-question run is saved to evidence/client_agent_run.txt.
"""
import asyncio
import json
import os
import re
import sys
import warnings
from pathlib import Path

import litellm
from dotenv import load_dotenv
from litellm import RateLimitError, acompletion
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

warnings.filterwarnings("ignore", message="Pydantic serializer warnings")
litellm.suppress_debug_info = True
load_dotenv()
MODEL = os.getenv("LLM_MODEL")
HERE = Path(__file__).parent

SYSTEM_PROMPT = """You are the stock assistant for a community pharmacy in Ghana.
Answer questions about stock, prices and expiry dates, and record sales.

Rules:
- Always use the tools to get stock, price and expiry information; never guess.
- For prices, use quote_price instead of doing arithmetic yourself.
- Only call record_sale when the user says a sale has been made or asks you to record one.
- If a tool refuses or returns nothing, tell the user clearly and relay its message.
- If several items match (e.g. tablets and syrup), say so and ask which one they mean.
- Keep answers short. Prices are in Ghana cedis (GHS)."""

QUESTIONS = [
    "Do we have amoxicillin 500mg?",
    "Which items expire within 60 days?",
    "What do 2 packs of paracetamol cost?",
    "Do we sell any inhalers?",
    "I just sold 3 packs of ibuprofen 400mg. Please record the sale.",
    "A customer wants 20 packs of Artemether-Lumefantrine 80/480mg. Record the sale.",
]

params = StdioServerParameters(command=sys.executable, args=["server.py"], cwd=str(HERE))


def tool_result_text(result) -> str:
    """Turn an MCP CallToolResult into the text we send back as the tool message."""
    if result.structuredContent is not None:
        return json.dumps(result.structuredContent)
    return "\n".join(c.text for c in result.content if getattr(c, "text", None))


async def ask_model(messages, schemas, retries=5):
    for attempt in range(retries + 1):
        try:
            return await acompletion(model=MODEL, messages=messages, tools=schemas,
                                     temperature=0)
        except RateLimitError as e:           # Groq free tier: wait and retry
            if attempt == retries:
                raise
            m = re.search(r"try again in ([\d.]+)s", str(e))
            await asyncio.sleep((float(m.group(1)) if m else 10) + 2)


async def run_agent(session, schemas, question, log, max_steps=6):
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question}]
    log(f"user: {question}")
    for _ in range(max_steps):
        resp = await ask_model(messages, schemas)
        msg = resp.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))
        if not msg.tool_calls:                                  # final answer
            log(f"assistant: {msg.content}")
            return msg.content
        for tc in msg.tool_calls:                               # action
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = None
            log(f"assistant: tool_call {tc.function.name}({json.dumps(args)})")
            if args is None:
                content = "Error: the arguments were not valid JSON."
            else:
                result = await session.call_tool(tc.function.name, args)
                content = tool_result_text(result)
            log(f"tool: {content[:600]}")                       # percept
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": content})
    answer = f"Stopped: reached max_steps ({max_steps}) without a final answer."
    log(answer)
    return answer


async def main(questions):
    lines = [f"Model: {MODEL}", ""]

    def log(line):
        print(line)
        lines.append(line)

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools        # discovery at run time
            schemas = [{"type": "function", "function": {
                "name": t.name, "description": t.description,
                "parameters": t.inputSchema}} for t in tools]
            log("Tools discovered from the MCP server: " + ", ".join(t.name for t in tools))
            for n, q in enumerate(questions, start=1):
                log(f"\n=== Question {n} ===")
                try:
                    await run_agent(session, schemas, q, log)
                except Exception as e:                          # don't crash the run
                    log(f"Error: {e}")
    return lines


if __name__ == "__main__":
    if not MODEL:
        sys.exit("LLM_MODEL is not set. Copy .env.example to .env first.")
    sys.stdout.reconfigure(errors="replace")
    if len(sys.argv) > 1:
        asyncio.run(main([" ".join(sys.argv[1:])]))
    else:
        out = asyncio.run(main(QUESTIONS))
        (HERE / "evidence" / "client_agent_run.txt").write_text("\n".join(out) + "\n",
                                                                encoding="utf-8")
