"""Lab 3, Wednesday: the Lab 2 ReAct agent, getting its tools from the MCP server.

The Thought / Action / Observation loop, the stop sequence and the error handling
are reused from lab02/react_agent.py. What changed:
  1. The tool list in the system prompt is generated from the server's tools
     (name, description, parameters) instead of being written by hand.
  2. MCP tools take several named arguments, so Action Input is now a JSON object,
     e.g. {"item": "amoxicillin", "strength": "500mg"}, and the parser decodes it.
  3. Running a tool means await session.call_tool(name, args), so the loop is async.

Usage (run from inside lab03/):
    python react_mcp_agent.py                    # saves evidence/react_via_mcp.txt
    python react_mcp_agent.py "your question"
"""
import asyncio
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "lab02"))
import react_agent as lab2  # noqa: E402  (Lab 2: parse, model call with retries)
from litellm import BadRequestError  # noqa: E402
from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402

from client_agent import tool_result_text  # noqa: E402

QUESTION = ("What would 3 packs of amoxicillin 500mg cost, and do we have enough "
            "in stock?")
params = StdioServerParameters(command=sys.executable, args=["server.py"], cwd=str(HERE))


def build_prompt(tools):
    """Change 1: the tool list comes from the MCP server, not a hand-written list."""
    lines = []
    for t in tools:
        props = t.inputSchema.get("properties", {})
        args = ", ".join(f'"{k}": {v.get("type", "string")}' for k, v in props.items())
        summary = (t.description or "").strip().splitlines()[0]
        lines.append(f"- {t.name}: {summary} Input: {{{args}}}")
    names = " | ".join([t.name for t in tools] + ["finish"])
    return f"""You are the stock assistant for a community pharmacy in Ghana.

You can use these tools (discovered from the pharmacy's MCP server):
{chr(10).join(lines)}
- finish: ends the task. The input is your final answer to the user (plain text).

You do NOT have function calling. Never call a tool directly; instead write the
action as plain text. Our code reads your text and runs the tool for you.

On every step reply in exactly this plain-text format and nothing else:
Thought: <your reasoning>
Action: {names}
Action Input: <a JSON object with the tool's arguments, or the final answer if finish>

Rules:
- Use only one Action per reply, then stop. Never write an Observation yourself.
- Always use the tools for stock, prices and expiry dates; never guess.
- Never do arithmetic in your head; use quote_price for any cost or total.
- Never repeat an action with the same input; the result will not change.
- If a tool refuses or returns nothing, say so honestly."""


def call_model(messages):
    """Lab 2's call_model, but a rejected native call is rewritten with JSON input."""
    try:
        reply = lab2._ask(messages)
        if reply:
            return reply
    except BadRequestError as e:
        if not lab2._failed_call(e):
            raise
    try:
        return lab2._ask(messages + [lab2.NO_FUNCTIONS])
    except BadRequestError as e:
        call = lab2._failed_call(e)
        if not call or not call["name"]:
            return ""
        return (f"Thought: [no written reasoning: the model made a native function call, "
                f"converted to text]\nAction: {call['name']}\n"
                f"Action Input: {json.dumps(call.get('arguments') or {})}")


async def run_agent(session, tools, question, max_steps=6):
    names = {t.name for t in tools}
    messages = [{"role": "system", "content": build_prompt(tools)},
                {"role": "user", "content": question}]
    trace = []

    def log(line):
        print(line)
        trace.append(line)

    log(f"Question: {question}")
    log(f"Model: {lab2.MODEL}")
    log("Tools discovered from the MCP server: " + ", ".join(sorted(names)))
    log("")
    done = set()
    for step in range(1, max_steps + 1):
        log(f"--- Step {step} ---")
        reply = call_model(messages)
        log(reply or "(empty reply from the model)")
        if reply:
            messages.append({"role": "assistant", "content": reply})
        action, action_input = lab2.parse(reply)
        if action is None:
            observation = (f"Your reply could not be parsed. Use the Thought / Action / "
                           f"Action Input format.\nThe user's question is still: {question}")
        elif action == "finish":
            log(f"\nFinal answer: {action_input}")
            return action_input, "\n".join(trace)
        elif action not in names:
            observation = f"Unknown action '{action}'. Use one of: {', '.join(sorted(names))}, finish."
        else:
            try:                                    # change 2: Action Input is JSON
                args = json.loads(action_input)
                if not isinstance(args, dict):
                    raise ValueError
            except ValueError:
                args = None
            if args is None:
                observation = ('Action Input must be a JSON object, e.g. '
                               '{"item": "amoxicillin", "strength": "500mg"}.')
            elif (action, json.dumps(args, sort_keys=True)) in done:
                observation = ("You already ran this exact action and its result will not "
                               "change. Use what you have, or finish.")
            else:                                   # change 3: run it on the MCP server
                result = await session.call_tool(action, args)
                observation = tool_result_text(result)
                done.add((action, json.dumps(args, sort_keys=True)))
        log(f"Observation: {observation}")
        messages.append({"role": "user", "content": f"Observation: {observation}"})
    answer = f"Stopped: reached max_steps ({max_steps}) without a final answer."
    log(f"\n{answer}")
    return answer, "\n".join(trace)


async def main(question, save):
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            _, trace = await run_agent(session, tools, question)
    if save:
        (HERE / "evidence" / "react_via_mcp.txt").write_text(trace + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    q = " ".join(sys.argv[1:])
    asyncio.run(main(q or QUESTION, save=not q))
