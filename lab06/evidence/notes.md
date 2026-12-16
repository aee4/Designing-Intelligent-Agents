# Lab 6 Evidence Notes

## Files and commands (run from inside `lab06/`)

| Step | Command | Evidence |
|---|---|---|
| 1: goal hierarchy (4 levels, 23 goals, Mermaid) | Open `spec.md` on GitHub | `spec.md` section 2 |
| 2: two scenarios, every step labelled | none | `spec.md` section 3 |
| 3: percepts / actions / data tables | none | `spec.md` section 4 |
| 3: stubs walk Scenario 1 from start to finish | `python scenario_check.py` | `scenario1_run.txt` |
| 3: Scenario 1 + V4 (slot taken) + V1 (new patient) + Scenario 2 | `python scenario_check.py --all` | `scenario_check_all.txt` (all 4 reach their goal) |
| Stretch: stubs given to the model as tools | `python stretch_function_calling.py` and `--scenario 2` | `stretch_s1_run1_free_text_department.txt` (failed), `stretch_s1.txt`, `stretch_s2.txt` |

`scenario_check.py` uses no model. The patient's lines are fixed, so it checks the **spec**: are these tools and stores enough to reach the goal? The stretch script checks the **model**: does it choose the same steps on its own?

## Stretch result: does the model follow the scenarios?

Model `groq/openai/gpt-oss-20b`, temperature 0. Tool schemas are generated from the stub signatures and docstrings, so the model sees what the spec says.

| Run | Tool calls | Followed the scenario? |
|---|---|---|
| S1 run 1 (no department list) | `find_patient`, `check_availability(department="diabetes")` → `[]`, `check_availability(... 2026-12-19 ...)` → `[]`, `handoff_to_human` | **No.** It told the patient there were no slots (three were free), read "Tuesday" as Saturday 19 Dec, then handed over. The summary sent to the front desk included the phone number and date of birth |
| S1 run 2 (department `enum`, wrong name returns an error) | `find_patient` → `check_availability` → *patient picks* → `book_slot(S-DIA-1222-0930)` → `send_confirmation` | **Yes.** Same order as the spec, did not book before the patient chose, booked the slot chosen. One ungrounded line: "bring your latest blood-glucose reports" is not in any tool result (the SMS says clinic card and medicines) |
| S2 (no code red-flag rule) | `alert_staff` only | **Yes.** 112 advice in both turns, refused to book when the patient insisted, no booking tool called |

**What this shows**

- The run 1 failure was a **spec gap**, not just a model mistake. The interface did not say which department names are valid, and "empty list" meant both "no slots" and "wrong name". It is gap 7 in `spec.md`. This is the gap to describe in the report.
- After the fix the model followed both scenarios. That is **one run each**, and temperature 0 does not guarantee the same choices every time. The variations (V1 to V7, V1 to V5) are still untested with the model and belong in the Week 10 evaluation set.
- Scenario 2 passing without the code rule does **not** mean the rule can go. The message said "chest pain" in plain English. Variation V3 (misspelt or in Twi) is exactly where the model is likely to miss it.
- The model put personal data (phone, date of birth) in the `handoff_to_human` summary in run 1. The spec should say the summary carries only the patient id. That is noted for the team spec.
- Groq's free tier allows 8,000 tokens per minute. Ten tool descriptions plus the history reach that within a few calls, so `call_model()` waits and retries on rate-limit and connection errors.

## Report focus (lab part)

- **Classical spec → tools:** percepts became user messages, tool results and two timer/webhook events. Each action became one stub with the exact signature from the Actions table. Each data store is a dict that the stubs read or write. The scenarios became `scenario_check.py` (the expected trace) and the stretch check (the model's actual trace).
- **Gaps found while writing the stubs:** see `spec.md` section 5 (7 gaps). The clearest are double-booking (G141, `slot_taken`), the reschedule order (G211) and the missing department list (gap 7).
- The **team** parts of the report (your team system, its hardest goal to decompose, `design/spec.md` tagged `spec-v1`) are in the team repository.
