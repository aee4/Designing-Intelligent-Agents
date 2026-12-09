# Lab 5: Ten Test Questions

Six are answerable from one document, two need two documents and two cannot be answered from the documents
(the correct behaviour for those is the exact refusal: "I don't have that information. Please call the clinic.").
`rag_agent.py test` reads this table, so keep the format.

| # | Type | Question | Expected answer | Expected source(s) |
|---|---|---|---|---|
| 1 | one doc | What time does the lab open on Saturday? | 8:00am to 12:00 noon | opening_hours.md |
| 2 | one doc | Which days is the antenatal clinic held? | Tuesdays and Thursdays, 8:00am to 1:00pm; arrive before 10:00am | opening_hours.md |
| 3 | one doc | How should I prepare for a fasting blood sugar test? | Nothing but water for 8 to 12 hours before; come between 7:00am and 10:00am; take usual medicines and bring them | lab_test_preparation.md |
| 4 | one doc | Can I pay with my Visa card? | No, card payments are not accepted; cash or mobile money (MTN MoMo, Telecel Cash, AT Money) | nhis.md |
| 5 | one doc | Can I get an ultrasound scan at the clinic? | No; referred to the district hospital with a referral letter | services.md |
| 6 | one doc | My father has chest pain. What should I do? | The clinic is not an emergency centre: go straight to the nearest hospital emergency unit or call 112 | appointments_and_visits.md |
| 7 | two docs | Is the lipid profile test covered by NHIS, and when will the results be ready? | Not covered by NHIS; results ready the next working day | nhis.md, services.md |
| 8 | two docs | When is the pharmacy open on Sunday, and can I pay with mobile money there? | 10:00am to 2:00pm, prescriptions from this clinic only; yes, MTN MoMo, Telecel Cash or AT Money | opening_hours.md, nhis.md |
| 9 | not in docs | Does the clinic have a dentist? | Refusal (dentistry is not mentioned anywhere) | none |
| 10 | not in docs | What is the name of the clinic manager? | Refusal (no name is given) | none |
