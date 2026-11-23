# AI-Use Log

Add one row every time you use an AI tool for lab work (see Lab Manual Section 4).
Copy the rows for each lab into that lab's report.

| Date | Lab | Tool | What I asked | What I used | What I changed or checked |
|---|---|---|---|---|---|
| 19 Nov | Lab 2 | Claude Code | Write tools.py, react_agent.py and concept-check answers following the Lab 2 manual steps | The tools, ReAct loop, error handling and draft answers | Checked the calculator rejects unsafe input, tested the loop's error handling, ran the agent myself to produce the traces |
| 23 Nov | Lab 2 | Claude Code | Complete the Lab 2 test evidence and re-run until all six traces work | Rate-limit retry, stricter prompt rules (look up facts, never repeat an action), Wikipedia intro fallback, empty-reply handling | Re-ran all six questions until each final answer was correct; kept the two new failure traces as evidence |
| 23 Nov | Lab 1 | Claude Code | Complete Lab 1 Steps 2-6 (hello_llm, PEAS, facts, campus bot, tests, concept check) | All Lab 1 files, the test runner and the concept-check answers | Ran the temperature comparison, the five-turn conversation and all six tests against the real model; recorded two real test failures and the prompt fix that solved them |
