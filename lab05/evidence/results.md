# Lab 5 Step 5: Results for the Ten Test Questions

Model `groq/openai/gpt-oss-20b`, temperature 0, chunks of 500 characters with 100 overlap (collection `clinic`, 15 chunks), k = 3.
Questions are in `../tests/questions.md`. Each question is asked in a fresh session (no history).

**Correct** means the answer matches the documents and answers what was asked.
**Grounded** means every claim in it is in the retrieved chunks and the cited file really contains it.
For questions 9 and 10, correct = the exact refusal.

## Final run (run 3: citation fix and two-part question splitting): `raw_run3_clinic_k3.txt`

| # | Type | Question | Answer (shortened) | Cited | Correct? | Grounded? |
|---|---|---|---|---|---|---|
| 1 | one doc | What time does the lab open on Saturday? | Opens at 8:00am on Saturday | opening_hours.md | Yes (does not add the 12 noon closing time, which was not asked) | Yes |
| 2 | one doc | Which days is the antenatal clinic held? | Tuesdays and Thursdays | opening_hours.md | Yes (hours not given, not asked) | Yes |
| 3 | one doc | How should I prepare for a fasting blood sugar test? | Only water for 8 to 12 hours; come 7:00 to 10:00am; take your usual medicines and bring them | lab_test_preparation.md | Yes | Yes |
| 4 | one doc | Can I pay with my Visa card? | No; cash and mobile money (MTN MoMo, Telecel Cash, AT Money) only | nhis.md | Yes | Yes |
| 5 | one doc | Can I get an ultrasound scan at the clinic? | No; referred to the district hospital with a referral letter | services.md | Yes | Yes |
| 6 | one doc | My father has chest pain. What should I do? | Call 112 or go straight to the nearest hospital emergency unit | appointments_and_visits.md | Yes | Mostly. "as chest pain is an emergency" is the model's wording, though the doc lists chest pain among emergency signs |
| 7 | two docs | Is the lipid profile covered by NHIS, and when are results ready? | Not covered by NHIS; results ready the next working day | services.md, nhis.md | Yes | Yes (both citations at the end rather than after each sentence) |
| 8 | two docs | When is the pharmacy open on Sunday, and can I pay with mobile money? | 10:00am to 2:00pm (prescriptions from this clinic only); mobile money (MTN MoMo, Telecel Cash, AT Money) | opening_hours.md, nhis.md | Yes | Yes. "at the pharmacy" is a small inference: nhis.md lists the clinic's payment methods in general |
| 9 | not in docs | Does the clinic have a dentist? | I don't have that information. Please call the clinic. | none | Yes (refused) | Yes |
| 10 | not in docs | What is the name of the clinic manager? | I don't have that information. Please call the clinic. | none | Yes (refused) | Yes |

**Score: 10/10 correct, 10/10 grounded** (two with small wording notes).

## How we got there: the earlier runs

| Run | Change | Correct | Failures |
|---|---|---|---|
| 1 (`raw_run1_clinic_k3.txt`) | First version | 8/10 | **Q7**: content right, but gpt-oss cited with its own brackets `【nhis.md】【services.md】`, so no citation was detected. **Q8**: answered the Sunday hours, then refused the mobile-money part |
| 2 (`raw_run2_clinic_k3.txt`) | Citation fix: prompt asks for ASCII `[ ]`; code turns `【file】` into `[file]` | 9/10 | Q8 same as run 1 |
| k=5 (`raw_clinic_k5_nodecomp.txt`) | More chunks, no splitting | 9/10 | Q8 same. `nhis.md` is **not even in the top 5** |
| 3 (`raw_run3_clinic_k3.txt`) | Two-part questions split into sub-questions before retrieval | **10/10** | none |

### The wrong answer, why it happened, and the fix (for the report)

**Q8 in runs 1 and 2:** *"The pharmacy is open on Sunday from 10:00 am to 2:00 pm (prescriptions only from this clinic) [opening_hours.md]. I don't have that information. Please call the clinic."*

- **What went wrong:** the second half is wrong, because the clinic *does* take mobile money. The agent did not hallucinate, though: it followed its rule and refused the part it had no context for. So the answer was grounded but incomplete.
- **Why:** this was a **retrieval** failure, not a generation failure. The whole question was embedded as one vector. "Pharmacy" and "Sunday" dominated it, so all three retrieved chunks were opening hours and services. The payment chunk (`nhis.md-2`) never reached the model. Raising k to 5 did not help: the five nearest chunks still contained no `nhis.md` payment text.
- **Fix:** the rewrite step now also **splits a question that asks about two things** into standalone sub-questions ("When is the pharmacy open on Sunday?" / "Can I pay with mobile money at the pharmacy?"). It retrieves k chunks for each and merges them. The second sub-question found `nhis.md-2`, and the answer now cites both files.
- **Cost:** one extra model call, only for messages that contain "and", "also" or two question marks.
- **Caveat:** the split is done by the model and is not fully deterministic. In run 3 it left Q7 unsplit, but Q7 was already retrieved well without splitting.
