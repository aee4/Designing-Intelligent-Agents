# Lab 3 Evidence Notes (for the report)

Model: `groq/openai/gpt-oss-20b`, temperature 0.

## Files in this folder

| File | What it shows |
|---|---|
| `function_calling.txt` | Step 1: native function calling. The model calls `check_stock(item="amoxicillin", strength="500mg")` and answers from the result. |
| `inspector_cli.txt` | Step 2: the MCP Inspector (CLI mode) listing the five tools and calling every one, plus reading the `stock://summary` resource. |
| `client_agent_run_v1.txt`, `tool_calls_v1.jsonl` | Steps 3-5, first run: the wrong tool call on question 3 (below). |
| `client_agent_run.txt`, `tool_calls.jsonl` | Steps 3-5, final run: six questions (one sale, one oversale) all answered correctly through MCP. The last two log lines are from the ReAct-over-MCP runs. |
| `sale_csv_diff.txt` | The sale really changed the stock file: Ibuprofen 400mg went from 60 to 57. (The CSV was restored afterwards so the sample data stays as provided.) |
| `react_via_mcp.txt` | Wednesday: the Lab 2 ReAct agent using the MCP server's tools. |

## Percepts and actions

| Tool | Type | Why |
|---|---|---|
| `check_stock`, `search_items`, `list_expiring`, `quote_price` | Read tools (percepts) | They only read the CSV and return data to the model. A wrong call wastes a step but changes nothing. |
| `record_sale` | Write tool (action / actuator) | It permanently changes the stock file. It validates everything itself: qty must be a whole number of 1 or more, the item must match exactly one row, it must not be expired, and there must be enough stock. |

## One wrong tool call and how the description fixed it

**Question 3:** "What do 2 packs of paracetamol cost?"

- **First run:** the model called `check_stock({"item": "paracetamol", "strength": ""})` instead of `quote_price`. It found two forms (tablets and syrup) and replied "Which one would you like to purchase?" **without giving any price**, so the question was not answered.
- **Cause:** nothing in `check_stock`'s description steered price questions elsewhere, and `quote_price` only returned an "ambiguous, please choose" message when several items matched, so it was no more useful than `check_stock`.
- **Fix (server only, no change to the agent):**
  1. Added "For 'what does it cost?' questions use quote_price instead." to the `check_stock` docstring.
  2. Changed `quote_price` so that when several items match it returns the total for **each** option.
- **Second run:** the model called `quote_price({"item": "paracetamol", "qty": 2, "strength": ""})` and answered "500 mg tablets: GHS 16.00; 120 mg/5 ml syrup: GHS 30.00. Which one would you like?"

This shows that the tool description is part of the prompt. Changing only the server's docstrings and return value changed the agent's tool choice.

## Lab 2 agent on MCP: what had to change

1. **Prompt:** the hand-written tool list was replaced by one generated from `session.list_tools()` (each tool's name, the first line of its description, and its parameters).
2. **Action Input format:** Lab 2 tools took a single string. MCP tools take several named arguments, so `Action Input` is now a JSON object, e.g. `{"item": "amoxicillin", "strength": "500mg", "qty": 3}`. The regex parser stayed the same, with a `json.loads` step after it and a corrective Observation if the JSON is invalid.
3. **Running tools:** `TOOLS[action](action_input)` became `await session.call_tool(action, args)`, so the loop became async.
4. **A rule had to be added back:** on the first run the model answered "3 packs cost GHS 105.00" by multiplying 3 x 35 itself after `check_stock`. The answer was right, but this broke Lab 2's "never do arithmetic in your head" rule, which the new prompt had lost. Adding "Never do arithmetic in your head; use quote_price for any cost or total" made it call `quote_price` (the saved trace).
