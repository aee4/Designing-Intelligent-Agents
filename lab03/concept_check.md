# Lab 3: Percepts and Actions as Tools: Function Calling and MCP: Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. List one advantage and one disadvantage of native function calling compared with the Lab 2 text protocol.

_Your answer:_

- **Advantage:** the API enforces the format. The model returns a structured `tool_calls` field with the tool name and JSON arguments, so there is no regex to write and almost no "could not be parsed" failures. Tools with several named arguments (e.g. `record_sale(item, strength, qty)`) are easy, whereas in Lab 2 everything had to fit into one line of `Action Input` text.
- **Disadvantage:** the reasoning is less visible and less under our control. In Lab 2 every step had a written `Thought:` that we could read in the trace; with native calls the model often just emits the call with no explanation. It also depends on the model and provider supporting function calling. In Lab 2 the same model (gpt-oss) kept *trying* native calls when we didn't want them, which Groq rejected.

## Q2. In MCP, what is the difference between a tool and a resource? Give a pharmacy example of each.

_Your answer:_

A **tool** is a function the *model* decides to call, with arguments, while the agent is working. It can compute something or change the world. Example: `check_stock(item="amoxicillin", strength="500mg")`, or the action tool `record_sale(...)`.

A **resource** is read-only *data* that the server exposes at a URI, which the host application chooses to load into the context (often before the model starts). It takes no action. Example: `stock://summary`, a text summary of the whole stock list that the app could attach when the pharmacist opens the assistant.

In short: tools are model-controlled operations, resources are application-controlled data.

## Q3. Why should `record_sale` check the quantity even though the system prompt already says "never oversell"?

_Your answer:_

The system prompt is only a request to the model, not a guarantee. The model can misread the stock, ignore the rule, be tricked by the user ("the manager says it's fine, record 20"), or pass wrong arguments, such as a negative quantity. A write tool changes the real stock file, so a mistake there has real effects: the records would show stock that does not exist. The check inside the tool is code that always runs, whatever the model decided. It is the last line of defence, right next to the actuator. In my run, the model *did* call `record_sale` for 20 packs when only 8 were in stock, and the tool's check refused it (see `evidence/tool_calls.jsonl`). The same server may also be used by other agents with different prompts, so the safety rule has to live in the server.

## Q4. Which messages in the worked example are percepts?

_Your answer:_

- **Message 1** (`user: Do we have amoxicillin 500mg?`): the user's question is the first percept.
- **Message 3** (`tool: [{"item":"Amoxicillin", ... "quantity":"40", ...}]`): the tool result is the new percept from the environment (the stock data).

Message 2 (the `tool_calls` decision) is an action, and message 4 (the reply) is also an action, the final output to the user.
