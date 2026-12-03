# Reflection on the complaint-reply skill

- **Where it helped:** every reply had the same short, plain format with a ticket and policy timeframes; sendable drafts went from 0/8 (baseline) to 4/8 (v1) and 6/8 (v2) on `tests/complaints.md`.
- **Where it helped most:** policy limits. The baseline offered a GHS 500 credit and three months at 10% off; with the skill the model offered only credits listed in `references/policy.md`.
- **Where it did not help:** a skill cannot create unique data. In v1 the model copied NL-2026-0412/0413 from the example into every reply, so the ticket number is now made by code and passed in as an input.
- **Still failing (v2):** case 1 calls an unrecorded payment an "overcharge" and promises no suspension; case 5 does not clearly refuse the GHS 2,000 request. The model avoids saying "no" and repeats the team's standard wording.
- **Lesson from the revision:** the new "answer any specific worry" rule fixed one gap but caused a new over-promise, so every SKILL.md change must be re-tested on all eight cases.
- **Known limitations:** tested on 8 fictional cases with one small model (gpt-oss-20b) at temperature 0; the `check` node's fixed criteria (apology, ticket, next step) do not fit praise messages; no check that replies stay within 80 to 150 words (case 8 was 34 words).
- **Next revision (v3):** add a rule against promising outcomes not in the policy (for example "we will not suspend"), and a worked example of politely refusing an out-of-policy request.
