# Lab 4: Defined Workflows and Reusable Agent Skills (SKILL.md): Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. A bank wants every loan enquiry classified as personal, business or mortgage and answered by a specialist template. Which pattern is this? Workflow or agent?

_Your answer:_

It is **routing**, and it is a **workflow**, not an agent. The steps are fixed in advance by the designer: classify the enquiry, then send it down one of three known paths, each with its own specialist template. The model only fills in one step (the classification, and perhaps the wording of the reply); it never decides what happens next. The categories are known, so there is nothing for an agent to plan. A workflow is cheaper, easier to test and more predictable, which matters for a bank. It is the same shape as our NetLink graph: `classify` → `join` → billing | network | account | other.

## Q2. Name the five workflow patterns and give a one-line Ghanaian business example of each.

_Your answer:_

1. **Prompt chaining** (one call's output is the next call's input): a Kumasi radio station drafts a news bulletin in English, and a second call translates the draft into Twi.
2. **Routing** (a classifier picks one specialised path): MTN MoMo support sorts each message into failed transfer, reversal request or PIN reset and sends it to the matching template or team.
3. **Parallelisation** (independent steps at the same time, results combined): when a Makola trader applies for a microloan, one call summarises their MoMo history while another checks their Ghana Card details, and the results are merged for the loan officer.
4. **Orchestrator–worker** (one call splits the task and hands out subtasks): for a tender, an orchestrator at an Accra construction firm splits the bid into cost estimate, materials list and timeline, gives each to a worker, then combines them.
5. **Evaluator–optimizer** (produce, evaluate, revise, with a cap): a tour company in Cape Coast drafts a hotel advert; an evaluator checks it against the GTA advertising rules and the brand style, and it is revised (at most twice) until it passes.

## Q3. Why is the `description` field the most important line in a SKILL.md?

_Your answer:_

Because it is the only part the system reads when deciding **whether** to use the skill. When there are many skills, the model does not load all of them; it sees only each skill's name and description and picks the ones that match the task. The full instructions, examples and reference files are loaded only after that choice. If the description is vague ("helps with customers"), the skill is either never loaded when it is needed or loaded for the wrong tasks, and then the rest of the file, however good, is wasted. So the description must say clearly **what** the skill does and **when** to use it, as ours does: "Drafts replies to NetLink Ghana customer complaints. Use when a complaint has been classified and needs a customer reply." It works like the context condition of a BDI plan: it decides when the plan applies.

## Q4. Should "look up a customer's balance" be a skill or a tool? Why?

_Your answer:_

A **tool**. Looking up a balance means **fetching live data** from the bank or ISP's system. A model cannot do that by itself, however good its instructions are; it needs code that queries the database and returns the real number. A skill is know-how (steps, rules, format, examples) for doing a kind of task well, but it gives the model no new access to the world, so with only a skill the model would have to guess the balance. A skill could still *use* the tool, for example "when replying about a bill, call `get_balance` first and quote the amount exactly". In our lab, the ticket number is the same kind of thing: in the v1 run the skill told the model to write a ticket number and it copied NL-2026-0412/0413 from the example into every reply. Unique, real values must come from code (a tool or the workflow), not from instructions.
