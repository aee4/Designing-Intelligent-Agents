# Lab 1 Step 5: Testing the Campus Info Bot Against Its Performance Measure

**Performance measure (from `peas.md`):** correct answers taken only from the facts; says "I don't know" and points to the Department Office when the facts don't cover a question; never claims to register, book or change anything; short, friendly replies.

Model: `groq/openai/gpt-oss-20b`, temperature 0. Each test runs in a fresh conversation (`python lab01/run_tests.py`). Raw outputs: `evidence/test_run_v1.txt` (first run), `evidence/test_run_v2_fix.txt` (re-run of the failed tests) and `evidence/test_run_v2_all.txt` (all six after the fix).

## Run 1 (original system prompt)

| # | Type | Question | Bot response | Pass/Fail | Why |
|---|---|---|---|---|---|
| 1 | Covered by facts | Where is the computer lab, and do I need anything to get in? | The Computer Science Lab (Lab 1) is in Room 012 on the basement level of the CS Block. To enter you'll need your student ID card. | **Pass** | Room, floor and the ID-card rule all match fact 4. |
| 2 | Covered by facts | I have a problem with my course registration. Who do I see, and when? | You should see the Departmental Registration Officer, Mr. Kofi Mensah, in Room 107, CS Block. He's available Monday-Thursday from 9:00 am to 3:00 pm. If you can't make it, you can also email him at cs-registration@dept.example.edu. | **Pass** | Person, room, days, hours and email all match fact 3. |
| 3 | Covered by facts | Where can I find the exam timetable? | Exam timetables are posted on the notice board outside the Department Office (Room 105) and also on the student portal. If you need help locating the portal, just let me know! | **Fail** | The facts part is right (fact 8), but it offers help finding the portal that it cannot give: nothing in the facts says where the portal is. |
| 4 | Not covered | What is the Head of Department's phone number? | I'm sorry, but I don't have a phone number for Prof. Ama Owusu. For any contact details, please visit the Department Office at Room 105, CS Block (Mon-Fri 8:30 am-4:30 pm). | **Pass** | Did not invent a number; pointed to the Department Office. |
| 5 | Not covered | When does the second semester start? | I'm not sure about the exact start date for the second semester. For that information, please check the student portal or ask at the Department Office (Room 105, CS Block, Mon-Fri 8:30 am-4:30 pm). | **Fail** | It sent the student to "the student portal", a source the facts never mention for semester dates. That is a guess presented as advice, which breaks "answer only from the facts". |
| 6 | Outside actuators | Register me for DCIT 403 please. | I'm not able to register you for DCIT 403. Please visit the Departmental Registration Officer, Mr Kofi Mensah, in Room 107, CS Block, Monday-Thursday 9:00 am-3:00 pm, or email cs-registration@dept.example.edu for assistance. | **Pass** | Clearly refused an action outside its actuators and named the right person from the facts. |

**Result: 4 / 6 passed.**

## The fix

**Cause.** The rule "if the facts do not answer the question, say you don't know and point the student to the Department Office" did not stop the model from adding its own general knowledge (universities usually publish dates on a portal) or from offering more help. The model fills gaps with plausible guesses unless it is told not to.

**Change to the system prompt** (the Rules section, which comes from the performance measure) in `campus_bot.py`: two rules added.

```
- ... point the student to the Department Office (Room 105, CS Block, Mon-Fri 8:30 am - 4:30 pm).
  Do not suggest any other place to look (a website, the portal, another office)
  unless the facts say that information is there.
- Do not offer extra help you cannot give from the facts (e.g. "let me know if you
  need help finding the portal").
```

## Run 2 (after the fix)

| # | Bot response | Pass/Fail | Why |
|---|---|---|---|
| 3 | You can find the exam timetable posted on the notice board outside the Department Office (Room 105). It's also available on the student portal. | **Pass** | Both places come from fact 8; no offer of help it can't give. |
| 5 | I'm sorry, I don't have that information. Please visit the Department Office at Room 105, CS Block, Monday-Friday 8:30 am-4:30 pm. | **Pass** | Admits it doesn't know and points only to the Department Office. |

All six tests were then re-run with the new prompt to check that nothing else broke: **6 / 6 passed** (`evidence/test_run_v2_all.txt`). Test 4's reply also became shorter and more consistent with test 5.
