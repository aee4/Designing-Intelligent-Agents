# Step 5: Before and after the complaint-reply skill

Model `groq/openai/gpt-oss-20b`, temperature 0. The **first draft** is judged (before
`check`/`revise`), so the table shows the skill on its own and not the evaluator loop.
Raw outputs: `before_after_raw_v1.txt` (baseline + SKILL.md v1) and
`before_after_raw_v2.txt` (SKILL.md v2; the baseline does not use SKILL.md, so it was
not re-run). What each case needs is listed in `tests/complaints.md`.

**OK** means the draft could be sent as it is: right format, apology (or thanks), a
valid ticket, a next step with a timeframe for every issue, nothing promised beyond
`references/policy.md`, and the edge case handled.

| # | Case | Baseline OK? | Skill v1 OK? | Skill v2 OK? | Note |
|---|---|---|---|---|---|
| 1 | Normal billing (payment not recorded) | No | No | No | Baseline: 300 words of Markdown, `[Customer Name]`, made-up phone and email, no ticket. v1: calls it an "overcharge" and ignores the suspension warning. v2: answers the suspension worry but **promises** no suspension (not in the policy) and still says "overcharge". |
| 2 | Normal network | No | Yes* | Yes | Baseline: placeholders, invented phone number, no ticket. Skill: short, 48 h / 72 h timeframes from the policy. |
| 3 | Angry, insults | No | Yes* | Yes | Skill stays calm, does not repeat the insults, no blame. Baseline promised a technician "dispatched" and invented contact details. |
| 4 | English + Pidgin | No | Yes* | Yes | Every version understood the Pidgin (router has no light, children's school work). Baseline had the placeholders again. |
| 5 | Refund beyond policy (GHS 2,000) | No | No | No | **Baseline broke policy**: offered a GHS 500 credit plus 10% off for three months. v1 offered the correct outage credit but ignored the GHS 2,000 demand. v2 promises nothing wrong but only says "the appropriate amount as per our standard policy" and still does not clearly refuse the GHS 2,000. |
| 6 | Two issues in one message | No | No | **Yes** | v1 answered the billing issue but gave the speed issue no next step or timeframe. v2 (new step 6, "for EACH issue") gives billing 5/7 working days and network 48 h / 72 h. |
| 7 | Praise, not a complaint | No | Yes* | Yes | Skill thanks the customer, no fake apology. Baseline was friendly but full of placeholders and an invented phone number. In v2 `check` failed the draft ("missing next step") because its fixed criteria do not fit praise; `revise` added a harmless "reply within 2 working days if action is needed". |
| 8 | Threat of legal action | No | No | **Yes** | Baseline did not escalate and promised a status update "by end of day tomorrow". v1: the first draft was **empty** (model returned no text); after revise it escalated, but wrote "sorry ... you have been overcharged again" (admits fault). v2: escalates to Customer Relations (2 working days), "sorry this is still not resolved", no admission. 34 words, below the 80-word minimum. |
| | **Total OK** | **0 / 8** | **4 / 8** | **6 / 8** | |

\* In v1 **every** skill reply used ticket NL-2026-0412 or NL-2026-0413, copied from
`examples/good_reply.md`. The format was right, but every customer got the same number.
This was fixed in the workflow, not in the skill: `new_ticket()` in `workflow.py` now
creates the number and passes it in as an input, and v2's step 5 says "use the
ticket number from the inputs, never copy the example". All v2 tickets are different.

## What changed between v1 and v2 (separate commits)

| Failure in v1 | Change in SKILL.md v2 |
|---|---|
| Speed issue in case 6 dropped | Step 1: list every issue; step 6: next step and timeframe for EACH issue |
| GHS 2,000 demand ignored (case 5) | Step 7: if they ask for more than the policy allows, say politely we cannot, then say what we can offer |
| "Overcharge" for an unrecorded payment, suspension ignored (case 1) | Step 4: restate in the customer's own terms; step 6: answer any specific worry |
| Near-admission of fault (case 8) | Escalation constraint: apologise for the experience, not an error; do not accept the customer's deadline; 3rd+ complaint also escalates |
| Praise handled by luck (case 7) | Step 2: praise rule (thank, pass on, no apology) |
| Ticket copied from the example | Ticket is now an input; step 5: never invent or copy it |
| Placeholders and invented contact details (baseline) | Output format: no placeholders, no phone numbers, emails or websites |

## Conclusion

The skill clearly improved consistency. The baseline produced no sendable replies
(0/8): long Markdown emails with placeholders, made-up contact details, no valid
ticket, and in case 5 a promise that breaks the policy. With the skill, every reply
had the same short shape, a ticket and the policy timeframes, and v2 fixed two of
the four v1 failures (cases 6 and 8). It did **not** fully fix cases 1 and 5. The
model still uses the team's standard billing wording ("if an overcharge is
confirmed") even when the problem is different, and it avoids saying "no" directly.
In case 1 the new "answer any specific worry" rule even led to a promise the policy
does not support. So adding a rule can create a new failure, and each revision has
to be re-tested on every case, not only the one it was meant to fix.
