# AI-Use Log

Add one row every time you use an AI tool for lab work (see Lab Manual Section 4).
Copy the rows for each lab into that lab's report.

| Date | Lab | Tool | What I asked | What I used | What I changed or checked |
|---|---|---|---|---|---|
| 19 Nov | Lab 2 | Claude Code | Write tools.py, react_agent.py and concept-check answers following the Lab 2 manual steps | The tools, ReAct loop, error handling and draft answers | Checked the calculator rejects unsafe input, tested the loop's error handling, ran the agent myself to produce the traces |
| 23 Nov | Lab 2 | Claude Code | Complete the Lab 2 test evidence and re-run until all six traces work | Rate-limit retry, stricter prompt rules (look up facts, never repeat an action), Wikipedia intro fallback, empty-reply handling | Re-ran all six questions until each final answer was correct; kept the two new failure traces as evidence |
| 23 Nov | Lab 1 | Claude Code | Complete Lab 1 Steps 2-6 (hello_llm, PEAS, facts, campus bot, tests, concept check) | All Lab 1 files, the test runner and the concept-check answers | Ran the temperature comparison, the five-turn conversation and all six tests against the real model; recorded two real test failures and the prompt fix that solved them |
| 25 Nov | Lab 3 | Claude Code | Complete Lab 3 (function calling, MCP server, client agent, tool-call log, Lab 2 agent on MCP, concept check) | server.py (5 tools, resource, prompt), function_calling.py, client_agent.py, react_mcp_agent.py, concept-check answers | Tested every tool directly and through the MCP Inspector CLI; ran the six questions through MCP; fixed one wrong tool choice (check_stock instead of quote_price) by changing tool descriptions; restored the stock CSV after the sale test |
| 25 Nov | Lab 3 | Claude Code | Check Lab 3 against the manual, refresh the MCP Inspector log and capture the Inspector screenshot | inspector_cli.txt (re-run on the current server.py) and inspector_screenshot.png (real Inspector UI, captured with an automated Edge window) | Claude Code compared the new log with the old one (only the two updated tool descriptions differ) and confirmed the stock CSV was unchanged; the test calls were removed from tool_calls.jsonl by restoring the committed version |
