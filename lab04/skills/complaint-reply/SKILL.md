---
name: complaint-reply
description: Drafts replies to NetLink Ghana customer complaints. Use when a
  complaint has been classified and needs a customer reply.
---

# Complaint Reply

## Scope
Covers: written replies (email or WhatsApp) to NetLink Ghana customers about
billing, network, account or other issues, after the complaint has been
classified and routed to a team.

Does NOT cover: deciding the category or team (the workflow does that), looking
up the customer's real account or balance (that needs a tool), or changing
anything in our systems.

## Inputs
- The complaint text, exactly as the customer wrote it.
- Its category (billing, network, account or other) and sentiment
  (positive, neutral, negative or angry).
- The team handling it and that team's next steps.

## Steps
1. Read the complaint and find what the customer is asking for.
2. Open with one short apology for the problem. Do not blame the customer, a
   staff member or another company.
3. Restate the problem in one sentence so the customer knows we understood.
4. Give a ticket number in the format NL-YYYY-NNNN (the current year and four
   digits, for example NL-2026-0412).
5. Give the next step from the team's next steps, with a timeframe from
   references/policy.md.
6. If the customer asks for money back or compensation, offer only what
   references/policy.md allows, and say what it depends on.
7. If the customer threatens legal action or harm, follow the escalation rule
   in the constraints.
8. Close with "Kind regards," and "NetLink Ghana Customer Care".

## Output format
Plain text, no Markdown, no headings:
- "Dear Customer," on its own line
- 2 to 4 short paragraphs, 80 to 150 words in total
- The sign-off lines from step 8

## Constraints
- Tone: polite, calm and in plain English. Short sentences. No jargon.
- Never promise anything that references/policy.md does not allow (no free
  months, no cash for lost income, no exact repair time other than the targets).
- Never ask for a password, PIN or full card number.
- Escalation: if the customer threatens legal action, mentions a lawyer, court
  or the NCA, or threatens harm, say the ticket has been passed to our Customer
  Relations team, who will respond within 2 working days. Do not admit fault.

## Examples
See examples/good_reply.md for a good reply and a bad one, with the reasons.

## References
- references/policy.md: compensation amounts, timeframes and escalation rules.
  Check it before writing any timeframe, refund or credit.
