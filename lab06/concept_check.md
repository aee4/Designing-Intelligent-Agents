# Lab 6: Prometheus System Specification for AI Agents: Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. Name the three Prometheus phases and one artefact from each.

_Your answer:_

1. **System specification**: what the system must do. Artefact: the **goal hierarchy** (also scenarios and the interface of percepts, actions and data). Our `spec.md` is this phase.
2. **Architectural design**: which agents there are and how they interact. Artefact: the **agent types and their interaction protocols** (for example an interaction diagram between a booking agent and a triage agent). This is Week 8.
3. **Detailed design**: what goes on inside each agent. Artefact: the **plans and capabilities** of each agent (for example a "book appointment" plan that uses `find_patient`, `check_availability` and `book_slot`). This is Week 9.

## Q2. Rewrite "Booking screen" as a goal.

_Your answer:_

**"Patient has a confirmed appointment"** (G1 in our spec). A goal is the outcome the patient wants, not the screen or function that delivers it. The same goal could be met by chat, a web form or a phone call. Writing it as an outcome also tells us when it is achieved: there is a booked slot and the patient has been told about it.

## Q3. Which question do you ask to move down a goal hierarchy, and which to move up?

_Your answer:_

- **Down: "How will this be achieved?"** For example, how is "Patient has a confirmed appointment" achieved? The patient is identified, the need is understood, a slot is found, and the slot is booked and confirmed.
- **Up: "Why is this needed?"** For example, why is "Old slot is released only after the new one is held" needed? So that a reschedule never leaves the patient with no appointment, which serves "Appointment is rescheduled".

If the "why" answer does not lead to a goal above, the subgoal is either unnecessary or a goal is missing. Stop going down when a goal can be met by a few clear actions.

## Q4. Why must "patient mentions chest pain" appear as a scenario, not just a rule in the prompt?

_Your answer:_

- **A rule in the prompt is only a request to the model.** The model may miss it, especially when chest pain comes in the middle of a booking, is misspelt or is written in Twi. A scenario forces us to say *exactly* what happens, step by step: detect, send the emergency message, alert staff, do not book, and what to do when the patient insists.
- **A scenario shows which actions and data are needed.** Writing Scenario 2 showed that the agent needs an `alert_staff` action, a `red_flags` store kept by clinical staff, an acknowledgement percept and a timeout. None of these exist if it is only one sentence in a prompt.
- **The variations become test cases.** V1 to V5 (vague symptom, writing for someone else, misspelling, no acknowledgement, patient insists) are cases we can run in Week 10. In our design the detection is also a **code rule run on every message**, so safety does not depend only on the model.

In our stretch run the model did follow Scenario 2 on its own, without the code rule (`evidence/stretch_s2.txt`). That is one run of one message, though. The scenario is what lets us test it many times and keep a safety net if the model misses it.
