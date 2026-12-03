# Lab 4 Evidence Notes (for the report)

Model: `groq/openai/gpt-oss-20b`, temperature 0. Run everything from inside `lab04/`.

## Files in this folder

| File | What it shows | Command |
|---|---|---|
| `step1_labels.txt` | Step 1 checkpoint: `classify` and `sentiment` called directly on the three sample complaints give billing/negative, network/negative, account/neutral. | `python workflow.py step1` |
| `graph.mmd`, `graph.md` | Step 2: the Mermaid graph from `app.get_graph().draw_mermaid()`. It matches the Part A drawing: START fans out to classify and sentiment, both join, `join` routes to four team nodes, all go to draft → check, check loops to revise or ends. | `python workflow.py graph` |
| `sample_runs.txt` | Steps 2 to 4: the three samples reach the right team node and get skill-formatted replies. classify and sentiment finish in different orders between runs, which shows they really run in parallel. | `python workflow.py samples` |
| `check_revise_run.txt` | Step 3 checkpoint: with a deliberately weakened draft prompt, `check` says "FAIL: missing apology and ticket number", `revise` fixes it, the second `check` says PASS (revisions=1, so the loop stops). | `python workflow.py forced-fail` |
| `before_after_raw_v1.txt` | Step 5, raw: 8 test complaints, baseline and SKILL.md v1. In this run only the final verdict was logged, so "check: PASS" with "final after 1 revision" means the first check failed. | `python workflow.py compare v1` |
| `before_after_raw_v2.txt` | Step 5, raw: the 8 complaints with SKILL.md v2 (skill only; the baseline does not use SKILL.md). Every check verdict is logged. | `python workflow.py compare v2 skill` |
| `before_after.md` | Step 5 table: baseline 0/8, skill v1 4/8, skill v2 6/8, with notes. | (written by hand from the raw files) |

## Where each workflow pattern is in the graph

| Pattern | Nodes |
|---|---|
| Parallelisation | `START → classify` and `START → sentiment`; `join` waits for both |
| Routing | conditional edge `join → billing / network / account / other` on `category` |
| Prompt chaining | `draft → check` (check reads the draft) |
| Evaluator–optimizer | `check → revise → check`, capped by `MAX_REVISIONS = 1` |
| Orchestrator–worker | not used (Lab 7) |

## Skill revisions (separate commits)

1. `lab04: LangGraph complaint workflow, complaint-reply skill v1, test complaints`
2. `lab04: v1 before/after run; ticket numbers now assigned by code, log every check verdict` (workflow change: ticket made by code)
3. `lab04: SKILL.md v2 - ...` (the skill revision based on the v1 failures)

## Problems met while running

- **Same ticket for everyone:** the model copied the example's ticket number. Fixed in code (`new_ticket()`), not in the skill.
- **Empty reply:** gpt-oss sometimes returns no text (v1, case 8). `llm()` now asks again up to twice.
- **Groq free tier:** the per-minute limit is handled by waiting and retrying. The first v2 run hit the **daily** limit of 200,000 tokens and crashed, so `compare` now saves after every case and can run a subset (`compare v2 skill 4-8`).

## Wednesday (n8n)

`../n8n_workflow.json` is the n8n version: Chat trigger → Read SKILL.md → Extract from File → Text Classifier and Sentiment Analysis in parallel → Merge → Basic LLM Chain "Draft reply" with the skill text in its system message, using a Google Gemini chat model. It contains no key: the credential is added in n8n. Still to do in the Codespace: import it, add the Gemini credential, run three complaints and save a canvas screenshot here as `n8n_canvas.png`.
