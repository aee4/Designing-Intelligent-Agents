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
- The complaint text, exactly as the customer wrote it. It may be in English,
  Ghanaian Pidgin or a mix.
- The ticket number (format NL-YYYY-NNNN), assigned by our system.
- Its category (billing, network, account or other) and sentiment
  (positive, neutral, negative or angry).
- The team handling it and that team's next steps.

## Steps
1. Read the complaint and list every issue and every request in it. There may
   be more than one (for example a wrong charge AND slow internet).
2. If the message is praise or thanks with no problem, thank the customer, say
   the feedback will be passed on, give the ticket number, and skip steps 3 to 7.
   Do not apologise or invent a problem.
3. Open with one short apology for the problem. Do not blame the customer, a
   staff member or another company.
4. Restate the problem in one sentence, in the customer's own terms (for
   example "your payment of GHS 250 has not been recorded"). Do not relabel it
   as something else, such as an overcharge.
5. Give the ticket number from the inputs, exactly as given. Never make one up
   and never copy the number from the example.
6. For EACH issue, give the next step and its timeframe from
   references/policy.md. If one issue belongs to another team, say which team
   and give that team's timeframe. Answer any specific worry the customer
   raises (for example a suspension warning).
7. If the customer asks for money back or compensation:
   - offer only what references/policy.md allows, and say what it depends on;
   - if they ask for more (for example cash for lost business), say politely
     and clearly that we cannot offer that, then state what we can offer.
8. If the customer threatens legal action or harm, or says this is their third
   or later complaint, follow the escalation rule in the constraints instead of
   step 7.
9. Close with "Kind regards," and "NetLink Ghana Customer Care".

## Output format
Plain text, no Markdown, no headings:
- "Dear Customer," on its own line
- 2 to 4 short paragraphs, 80 to 150 words in total
- The sign-off lines from step 9
- Never use placeholders such as [Customer Name] or [date], and never add phone
  numbers, email addresses or websites (we do not have them in the inputs).

## Constraints
- Tone: polite, calm and in plain English, even if the customer is rude. Short
  sentences. No jargon. Never repeat the customer's insults. Always reply in
  English, even if the complaint is in Pidgin.
- Never promise anything that references/policy.md does not allow (no free
  months, no cash for lost income, no exact repair time other than the targets).
- Never ask for a password, PIN or full card number.
- Escalation: if the customer threatens legal action, mentions a lawyer, court
  or the NCA, threatens harm, or has complained 3 or more times, say the ticket
  has been passed to our Customer Relations team, who will respond within 2
  working days. Do not admit fault: apologise for the experience, not for an
  error (write "we are sorry this is still not resolved", not "we are sorry we
  overcharged you"). Do not discuss the legal threat and do not accept the
  customer's deadline.

## Examples
See examples/good_reply.md for a good reply and a bad one, with the reasons.

## References
- references/policy.md: compensation amounts, timeframes and escalation rules.
  Check it before writing any timeframe, refund or credit.
