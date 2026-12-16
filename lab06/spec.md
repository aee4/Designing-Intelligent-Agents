# Lab 6: System Specification: Polyclinic Outpatient Appointment Agent

**Prometheus phase:** system specification (phase 1 of 3).
**System:** a chat agent for a fictional polyclinic. Patients use it to book, reschedule or cancel outpatient appointments. It checks doctor availability, and it directs anyone who reports emergency symptoms to emergency care.

Code that follows this spec: `tools_stub.py` has one stub per action, and `scenario_check.py` runs Scenario 1 (and Scenario 2) by calling the stubs in order. The output is in `evidence/`.

---

## 1. System goals

Taken from the problem statement. Each goal is written as an **outcome**, not a screen or a function.

1. **Patients have confirmed outpatient appointments** with the right department, at a time that suits them.
2. **Appointment changes are handled**: a patient can move or cancel a booking, and a cancelled slot goes back to other patients.
3. **Patients are kept safe**: anyone who reports emergency symptoms is sent to emergency care at once and is never just given a slot.
4. **Requests the agent cannot handle reach a person**: medical advice, prescriptions, complaints and anything it does not understand.

## 2. Goal hierarchy

To move **down**, ask "how will this be achieved?". To check **upwards**, ask "why is this needed?". The tree shows decomposition, not order. Order is shown in the scenarios.

The tree has **4 levels and 23 goals**.

```mermaid
graph TD
  G0["Outpatient appointments are managed"]

  G0 --> G1["Patient has a confirmed appointment"]
  G0 --> G2["Appointment changes are handled"]
  G0 --> G3["Patients are kept safe"]
  G0 --> G4["Out-of-scope requests reach a person"]

  G1 --> G11["Patient is identified"]
  G1 --> G12["Patient's need is understood"]
  G1 --> G13["A suitable slot is found"]
  G1 --> G14["Slot is booked and confirmed"]

  G11 --> G111["Existing record is matched"]
  G11 --> G112["New patient is registered, with consent"]

  G12 --> G121["Department or doctor is chosen"]
  G12 --> G122["Preferred dates are known"]

  G14 --> G141["Booking is recorded without double-booking"]
  G14 --> G142["Patient receives confirmation"]

  G2 --> G21["Appointment is rescheduled"]
  G2 --> G22["Appointment is cancelled and the slot is freed"]
  G21 --> G211["Old slot is released only after the new one is held"]

  G3 --> G31["Emergency symptoms are detected in every message"]
  G3 --> G32["Patient is directed to emergency care"]
  G3 --> G33["Triage staff are alerted"]

  G4 --> G41["Medical questions are referred to clinical staff"]
  G4 --> G42["Unclear requests are handed to the front desk"]
```

### Checking upwards ("why?")

| Goal | Why is it needed? |
|---|---|
| G112 New patient is registered, with consent | Without a record, the booking cannot be tied to a person (G11). Consent is needed because it stores personal data. |
| G141 Booking is recorded without double-booking | Two patients chatting at the same time could pick the same slot, and the booking must still be valid (G14). |
| G211 Old slot released only after the new one is held | If the old slot is freed first and the new one turns out to be taken, the patient ends up with no appointment at all (G21). |
| G31 Emergency symptoms detected in every message | A patient may mention chest pain halfway through a booking, not only in the first message (G3). |
| G33 Triage staff are alerted | The agent cannot treat anyone or check that the patient got help. A person must follow up (G3). |
| G41 Medical questions referred to clinical staff | The agent's actions can book, move and cancel. It must not give clinical advice (G4). |

Leaves stop where a few clear actions achieve the goal. For example, G13 is `check_availability`, then offering the slots.

---

## 3. Scenarios

Step labels: **Goal**, **Action** (a tool call that does something), **Percept** (something that comes in: a message, a tool result, a timer) or **Other** (an internal step or a sub-scenario).

### Scenario 1: Normal booking

- **Goal:** G1 Patient has a confirmed appointment
- **Trigger:** a returning patient writes: *"Hello, I'd like to book the diabetes clinic next week. My number is 024 123 4567, date of birth 12/03/1968."*

| # | Type | Step | Tool / data |
|---|---|---|---|
| 1 | Percept | Patient message arrives on the chat channel | `patient_message` |
| 2 | Goal | G31: check the message for emergency symptoms | |
| 3 | Other | No red flags found, so the booking continues | `red_flags` list (read) |
| 4 | Goal | G11: identify the patient | |
| 5 | Action | Look up the record by phone number and date of birth | `find_patient(phone, date_of_birth)` |
| 6 | Percept | One matching record comes back (patient id P-0412) | patient record |
| 7 | Goal | G12: understand the need (department: Diabetes clinic; dates: next week) | |
| 8 | Goal | G13: find a suitable slot | |
| 9 | Action | Ask for free slots in the Diabetes clinic for next week | `check_availability(department, date_from, date_to)` |
| 10 | Percept | Three free slots come back | slot list |
| 11 | Action | Offer the three slots to the patient | `send_message(conversation_id, text)` |
| 12 | Percept | Patient picks one: *"Tuesday 9:30 please"* | `patient_message` |
| 13 | Goal | G141: record the booking without double-booking | |
| 14 | Action | Book the chosen slot for P-0412 | `book_slot(patient_id, slot_id)` |
| 15 | Percept | Booking confirmed with booking id | booking result |
| 16 | Goal | G142: patient receives confirmation | |
| 17 | Action | Send an SMS with the date, time, department and what to bring | `send_confirmation(patient_id, appointment_id)` |
| 18 | Action | Reply in the chat with the same details | `send_message(...)` |

**Variations**

| # | Where | What happens | Change to the scenario |
|---|---|---|---|
| V1 | step 6 | No record found (new patient) | Sub-scenario: ask for consent, then `register_patient(name, phone, date_of_birth, consent=True)`. If there is no consent, the agent gives the front-desk number and does not store anything. |
| V2 | step 6 | Two or more records match | Do not guess. Ask one more detail (full name). If it still is not clear, hand over with `handoff_to_human`. |
| V3 | step 10 | No free slots in that range | Offer the earliest slots after the range. If there are none in 4 weeks, hand over to the front desk. |
| V4 | step 15 | `book_slot` returns `slot_taken` (another patient booked it after step 10) | Go back to step 9, re-check and offer fresh slots. Tell the patient why. |
| V5 | step 12 | Patient stops replying | Nothing is booked. The offered slots were never held, so nothing needs releasing. |
| V6 | any step | Patient mentions an emergency symptom (e.g. *"also my chest has been hurting"*) | Stop the booking and run **Scenario 2**. The red-flag check (step 2) runs on **every** message, not just the first. |
| V7 | step 17 | SMS fails | The booking stands. The chat reply (step 18) still gives the details and asks the patient to note them. The failure is logged for staff. |

### Scenario 2: Patient mentions chest pain

- **Goal:** G3 Patients are kept safe
- **Trigger:** *"I want to see a doctor tomorrow. I've had chest pain since this morning and my left arm feels heavy."*

| # | Type | Step | Tool / data |
|---|---|---|---|
| 1 | Percept | Patient message arrives | `patient_message` |
| 2 | Goal | G31: check for emergency symptoms | |
| 3 | Other | Red flag matched: "chest pain". This is checked by a **code rule** (keyword list), so it does not depend on the model noticing it | `red_flags` list (read) |
| 4 | Goal | G32: direct the patient to emergency care | |
| 5 | Action | Send the fixed emergency message: call 112 or go to the nearest emergency unit now; do not wait for an appointment | `send_message(...)` with fixed text |
| 6 | Goal | G33: alert triage staff | |
| 7 | Action | Alert the triage nurse with the conversation id, the matched symptom and the message text | `alert_staff(conversation_id, reason, message_excerpt)` |
| 8 | Percept | Alert acknowledged by the nurse on duty | alert acknowledgement |
| 9 | Other | The booking flow is **not** continued in this conversation. No slot is offered | |
| 10 | Percept | Patient replies: *"It's not that bad, just book me for tomorrow"* | `patient_message` |
| 11 | Action | Repeat the emergency advice and say that a nurse will call. Do not book | `send_message(...)` |

**Variations**

| # | Where | What happens | Change to the scenario |
|---|---|---|---|
| V1 | step 3 | The symptom is vaguer (*"my chest feels tight when I climb stairs, for a month"*) | Still treated as a red flag. The agent cannot judge how serious it is, so it gives the same advice and alerts staff. The nurse decides. |
| V2 | step 1 | Patient is writing for someone else (*"my father has chest pain"*) | Same steps. The advice is about the father. |
| V3 | step 1 | Symptom written in Twi, Pidgin or misspelt (*"ches pain"*) | The keyword rule may miss it, so the model also checks for red flags (a second layer). If either one flags it, Scenario 2 runs. This case belongs in the Week 10 test set. |
| V4 | step 8 | No acknowledgement within 5 minutes (timer percept) | Alert again to the backup phone. The patient has already been told to call 112, so they are never left waiting on the agent. |
| V5 | step 10 | Patient insists on booking a routine slot | Never book a slot instead of emergency care. A nurse may book a follow-up after triage (a human action, outside the agent). |

---

## 4. Interface

### Percepts (what comes in)

| Percept | Source | Information carried | Becomes, in the LLM agent |
|---|---|---|---|
| Patient message | Chat channel (web chat or WhatsApp webhook) | Conversation id, message text, time | New user message in the history; trigger for the red-flag check |
| Patient record result | `find_patient` | Zero, one or many records: id, name, phone, date of birth | Tool result |
| Registration result | `register_patient` | New patient id, or an error | Tool result |
| Free slots | `check_availability` | List of slots: slot id, doctor, department, start time | Tool result |
| Booking result | `book_slot` / `reschedule_appointment` | `confirmed` with appointment id, or `slot_taken` | Tool result |
| Cancellation result | `cancel_appointment` | `cancelled` / `not_found` / `too_late` (less than 2 h before) | Tool result |
| SMS delivery status | SMS gateway, through `send_confirmation` | `sent` or `failed` | Tool result (V7 of Scenario 1) |
| Staff alert acknowledgement | Triage nurse's phone or dashboard | Alert id, staff name, time | Event (webhook) back into the conversation |
| Alert timeout | Timer, 5 minutes after `alert_staff` | Alert id | Timer event (V4 of Scenario 2) |
| Patient silence | Timer, 30 minutes with no reply | Conversation id | Timer event that closes the conversation (V5 of Scenario 1) |

### Actions (what the agent does)

"Human approval" here means approval by **clinic staff** before the action runs. Several actions instead need the **patient's explicit confirmation** in the chat. That is shown separately.

| Action | Python signature | Side effects | Human approval? |
|---|---|---|---|
| Find patient | `find_patient(phone: str, date_of_birth: str) -> list[dict]` | None (read only) | No |
| Register patient | `register_patient(name: str, phone: str, date_of_birth: str, consent: bool) -> dict` | Creates a patient record (personal data) | No staff approval. Patient consent is required, and the function refuses without it |
| Check availability | `check_availability(department: str, date_from: str, date_to: str) -> list[dict]` | None (read only) | No |
| Book slot | `book_slot(patient_id: str, slot_id: str) -> dict` | Takes a slot from the schedule; creates an appointment | No. The patient must pick the slot first (step 12) |
| Reschedule appointment | `reschedule_appointment(appointment_id: str, new_slot_id: str) -> dict` | Books the new slot, then frees the old one, in one step (G211) | No. The patient confirms the new time |
| Cancel appointment | `cancel_appointment(appointment_id: str, reason: str) -> dict` | Frees the slot; marks the appointment cancelled | No. The patient must confirm ("Cancel Tuesday 9:30? yes/no") |
| Send message | `send_message(conversation_id: str, text: str) -> dict` | Text shown to the patient | No |
| Send confirmation | `send_confirmation(patient_id: str, appointment_id: str) -> dict` | Sends an SMS to the patient's phone | No |
| Alert staff | `alert_staff(conversation_id: str, reason: str, message_excerpt: str) -> dict` | Pages the triage nurse on duty | No. It must never wait for approval, because it is the safety action |
| Hand off to human | `handoff_to_human(conversation_id: str, summary: str) -> dict` | Puts the conversation in the front-desk queue; the agent stops replying | No |

Nothing in this system needs staff approval **before** it runs. The risky actions (book, reschedule, cancel) affect only the patient's own appointment, and the patient confirms them. Lab 9 adds approval for actions such as refunds. If a future version lets the agent **override** a full clinic or book same-day emergency slots, that would need staff approval.

### Data (stores)

| Store | Read by | Written by | Personal data? |
|---|---|---|---|
| `patients` (id, name, phone, date of birth) | `find_patient`, `send_confirmation` | `register_patient` | **Yes**: identifies a person |
| `schedule` (doctor rotas and slots per department) | `check_availability`, `book_slot`, `reschedule_appointment` | `book_slot`, `reschedule_appointment`, `cancel_appointment` (slot status only) | No |
| `appointments` (id, patient id, slot id, department, status) | `cancel_appointment`, `reschedule_appointment`, `send_confirmation` | `book_slot`, `reschedule_appointment`, `cancel_appointment` | **Yes, health-related.** Which clinic a person attends (e.g. the diabetes or HIV clinic) is health information. Special personal data under Act 843 |
| `red_flags` (emergency symptom keywords and the fixed emergency message) | red-flag check | Clinical staff only, by hand | No |
| `staff_alerts` (alert id, conversation id, matched symptom, excerpt, acknowledgement) | Triage dashboard | `alert_staff` | **Yes, health information** (symptoms). Keep for as short a time as audit allows; staff access only |
| `conversation_log` (message history) | The agent (short-term memory, this conversation only) | Every message | **Yes**: can contain symptoms. Do not keep it after the conversation ends, except as the excerpt in `staff_alerts` |

The agent never asks for or stores a diagnosis, NHIS number or Ghana Card number. None of the goals needs them (see Lab 5, `notes.md`).

---

## 5. Gaps found while writing the stubs

Writing `tools_stub.py` and running `scenario_check.py` forced decisions that the first draft of the goals and scenarios did not make. Each one changed this spec.

1. **How is a patient identified?** The first draft said only "Identify patient". To write `find_patient` I had to choose its arguments. A name alone matches many people, and a phone number can be shared by a family. So it became **phone + date of birth**, and V2 (several matches) was added to Scenario 1.
2. **Double-booking.** The stub for `book_slot` needed a result for "slot no longer free", because slots are offered at step 11 but booked only at step 14. Another patient can take the slot in between. This added goal **G141** ("without double-booking"), the `slot_taken` result and variation V4. The stubs mark one slot as already taken so that `scenario_check.py --variation slot_taken` shows the retry.
3. **Rescheduling is not "cancel + book".** Writing `reschedule_appointment` as two calls showed the failure: if the cancel works and the booking then fails, the patient has lost both slots. This added goal **G211**, and the action became one call that holds the new slot before freeing the old one.
4. **Who detects the emergency?** The first draft of Scenario 2 had the model "notice" chest pain. In the stub there was no tool for that, which made the question visible. The red-flag check is now a **code rule run on every message** (a keyword list kept by clinical staff), and the model is only a second layer for misspellings and other languages (V3). It is labelled Other in the scenario, not Action, because it changes nothing outside the agent.
5. **What does "human approval" mean here?** Filling in the Actions table showed that the bookings need the *patient's* confirmation, not *staff* approval. The column now says which is which.
6. **An action is not its own acknowledgement.** The first stub of `alert_staff` returned "acknowledged by nurse" straight away, so the first run of `scenario_check.py` printed the acknowledgement twice and hid the real question: what if nobody answers? The acknowledgement is now a separate percept (stub `acknowledge_alert`, standing in for the dashboard webhook), and the **alert timeout** timer percept and variation V4 of Scenario 2 were added.
7. **Department names were never specified** (found in the stretch run, `evidence/stretch_s1_run1_free_text_department.txt`). Given the stubs as tools, the model called `check_availability(department="diabetes")`. The stub expected "Diabetes clinic", returned an empty list, and the model told the patient there were **no slots** when three were free. It then guessed that "Tuesday" was 19 December (a Saturday) and finally handed the conversation to the front desk. The spec now has a closed list of departments (`DEPARTMENTS` in the stubs, an `enum` in the tool schema), and a wrong name returns an **error** listing the valid names instead of an empty list. An empty list must mean only "no free slots". After the fix the same run followed Scenario 1 exactly (`evidence/stretch_s1.txt`).

Valid departments: General OPD, Diabetes clinic, Antenatal clinic, Eye clinic, Dental clinic, Physiotherapy.

## 6. Mapping to an LLM agent (for the report)

| Prometheus element | In this agent |
|---|---|
| Goals G1 to G4 | Tasks in the system prompt; G3 also as a code rule that runs before the model |
| Scenario 1 and 2 | Expected traces; `scenario_check.py` prints them step by step |
| Percepts | User messages, tool results, timer and webhook events (see the Percepts table) |
| Actions | Tool calls, one stub each in `tools_stub.py` |
| Data | The stores that the tools read and write (`patients`, `schedule`, `appointments`, ...) |
| Variations | Test cases for the Week 10 evaluation set (V3 of Scenario 2 first) |
