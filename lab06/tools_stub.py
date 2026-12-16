"""Lab 6, Step 3: one stub per action in spec.md (polyclinic appointment agent).

Every function has the signature from the Actions table and a docstring taken from
the spec. Nothing real happens: the "stores" are small in-memory dicts with fake data,
so the stubs can be called in scenario order (scenario_check.py) or handed to a model
as tools later.

All people, numbers and dates are fictional.
"""
from __future__ import annotations

import itertools
from datetime import date

# ---------------------------------------------------------------- fake stores
# patients: personal data (spec section 4, Data table)
PATIENTS: dict[str, dict] = {
    "P-0412": {"id": "P-0412", "name": "Akosua Mensah", "phone": "0241234567",
               "date_of_birth": "1968-03-12"},
    "P-0377": {"id": "P-0377", "name": "Kwame Boateng", "phone": "0209876543",
               "date_of_birth": "1990-07-01"},
}

# schedule: no personal data. status is "free" or "booked".
SCHEDULE: dict[str, dict] = {
    "S-DIA-1222-0900": {"slot_id": "S-DIA-1222-0900", "department": "Diabetes clinic",
                        "doctor": "Dr. Owusu", "start": "2026-12-22 09:00", "status": "booked"},
    "S-DIA-1222-0930": {"slot_id": "S-DIA-1222-0930", "department": "Diabetes clinic",
                        "doctor": "Dr. Owusu", "start": "2026-12-22 09:30", "status": "free"},
    "S-DIA-1224-1000": {"slot_id": "S-DIA-1224-1000", "department": "Diabetes clinic",
                        "doctor": "Dr. Owusu", "start": "2026-12-24 10:00", "status": "free"},
    "S-DIA-1224-1100": {"slot_id": "S-DIA-1224-1100", "department": "Diabetes clinic",
                        "doctor": "Dr. Asante", "start": "2026-12-24 11:00", "status": "free"},
    "S-GOPD-1221-0800": {"slot_id": "S-GOPD-1221-0800", "department": "General OPD",
                         "doctor": "Dr. Adjei", "start": "2026-12-21 08:00", "status": "free"},
}

# The only valid department names (spec, gap 7). check_availability takes one of these.
DEPARTMENTS = ["General OPD", "Diabetes clinic", "Antenatal clinic", "Eye clinic",
               "Dental clinic", "Physiotherapy"]

# appointments: health-related personal data (which clinic a person attends)
APPOINTMENTS: dict[str, dict] = {}

# red_flags: kept by clinical staff, read only for the agent
RED_FLAGS = ["chest pain", "difficulty breathing", "can't breathe", "unconscious",
             "fainted", "heavy bleeding", "seizure", "fits", "stroke",
             "face drooping", "severe headache", "suicid"]
EMERGENCY_MESSAGE = ("This may be an emergency. Please call 112 now or go straight to the "
                     "nearest hospital emergency unit. Do not wait for an appointment. "
                     "A nurse from the clinic will also call you.")

STAFF_ALERTS: list[dict] = []
OUTBOX: list[dict] = []          # what the patient would see / receive

_counters: dict[str, itertools.count] = {}


def _next_id(prefix: str) -> str:
    counter = _counters.setdefault(prefix, itertools.count(1))
    return f"{prefix}-{next(counter):04d}"


# ------------------------------------------------------------ percept helper
def check_red_flags(text: str) -> list[str]:
    """Return the red-flag keywords found in a patient message.

    Not an action (it changes nothing outside the agent): it is the code rule for
    goal G31, run on EVERY message before the model sees it (spec, gap 4).
    """
    low = text.lower()
    return [flag for flag in RED_FLAGS if flag in low]


# ------------------------------------------------------------------- actions
def find_patient(phone: str, date_of_birth: str) -> list[dict]:
    """Find patient records matching a phone number AND a date of birth.

    Read only. Returns zero, one or many records (id, name, phone, date_of_birth).
    Zero -> Scenario 1 V1 (register). Many -> V2 (ask one more detail, or hand over).
    """
    digits = "".join(ch for ch in phone if ch.isdigit())
    return [p for p in PATIENTS.values()
            if p["phone"] == digits and p["date_of_birth"] == date_of_birth]


def register_patient(name: str, phone: str, date_of_birth: str, consent: bool) -> dict:
    """Create a patient record. Writes personal data, so it REFUSES without consent.

    Returns {"status": "registered", "patient_id": ...} or
    {"status": "refused", "reason": "no consent"}.
    """
    if not consent:
        return {"status": "refused", "reason": "no consent"}
    pid = _next_id("P")
    PATIENTS[pid] = {"id": pid, "name": name,
                     "phone": "".join(ch for ch in phone if ch.isdigit()),
                     "date_of_birth": date_of_birth}
    return {"status": "registered", "patient_id": pid}


def check_availability(department: str, date_from: str, date_to: str) -> list[dict]:
    """List free slots for a department between two dates (YYYY-MM-DD, inclusive).

    department must be exactly one of: General OPD, Diabetes clinic, Antenatal clinic,
    Eye clinic, Dental clinic, Physiotherapy. Any other name returns an error, not
    an empty list, so "no slots" is never confused with "wrong name".

    Read only. Each slot: slot_id, doctor, department, start. An empty list -> V3.
    NOTE: slots are NOT held. Another patient can book one before this patient picks
    it, which is why book_slot can return slot_taken (spec, gap 2).
    """
    if department not in DEPARTMENTS:
        return [{"error": f"unknown department {department!r}",
                 "valid_departments": DEPARTMENTS}]
    lo, hi = date.fromisoformat(date_from), date.fromisoformat(date_to)
    return [
        {k: s[k] for k in ("slot_id", "doctor", "department", "start")}
        for s in SCHEDULE.values()
        if s["department"] == department
        and s["status"] == "free"
        and lo <= date.fromisoformat(s["start"][:10]) <= hi
    ]


def book_slot(patient_id: str, slot_id: str) -> dict:
    """Book a slot for a patient. Takes the slot and creates an appointment.

    Call only after the patient has picked the slot. Returns
    {"status": "confirmed", "appointment_id", "start", "department", "doctor"},
    {"status": "slot_taken"} if it was booked since check_availability (V4), or
    {"status": "error", "reason"} for an unknown patient or slot.
    """
    if patient_id not in PATIENTS:
        return {"status": "error", "reason": "unknown patient"}
    slot = SCHEDULE.get(slot_id)
    if slot is None:
        return {"status": "error", "reason": "unknown slot"}
    if slot["status"] != "free":
        return {"status": "slot_taken"}
    slot["status"] = "booked"
    aid = _next_id("A")
    APPOINTMENTS[aid] = {"id": aid, "patient_id": patient_id, "slot_id": slot_id,
                         "department": slot["department"], "status": "booked"}
    return {"status": "confirmed", "appointment_id": aid, "start": slot["start"],
            "department": slot["department"], "doctor": slot["doctor"]}


def reschedule_appointment(appointment_id: str, new_slot_id: str) -> dict:
    """Move an appointment to a new slot in ONE step (goal G211).

    The new slot is taken first; the old slot is freed only if that worked, so the
    patient never ends up with no appointment (spec, gap 3). Call after the patient
    has confirmed the new time. Returns "rescheduled", "slot_taken" or "error".
    """
    appt = APPOINTMENTS.get(appointment_id)
    if appt is None or appt["status"] != "booked":
        return {"status": "error", "reason": "no active appointment"}
    new = SCHEDULE.get(new_slot_id)
    if new is None:
        return {"status": "error", "reason": "unknown slot"}
    if new["status"] != "free":
        return {"status": "slot_taken"}
    new["status"] = "booked"                       # 1. hold the new slot
    SCHEDULE[appt["slot_id"]]["status"] = "free"   # 2. only then free the old one
    appt["slot_id"] = new_slot_id
    return {"status": "rescheduled", "appointment_id": appointment_id,
            "start": new["start"], "doctor": new["doctor"]}


def cancel_appointment(appointment_id: str, reason: str) -> dict:
    """Cancel an appointment and free its slot for other patients.

    Call only after the patient has answered yes to "Cancel <date time>?".
    Returns "cancelled" or "not_found". (A real version would also return
    "too_late" for less than 2 hours before the slot.)
    """
    appt = APPOINTMENTS.get(appointment_id)
    if appt is None or appt["status"] != "booked":
        return {"status": "not_found"}
    appt["status"] = "cancelled"
    appt["cancel_reason"] = reason
    SCHEDULE[appt["slot_id"]]["status"] = "free"
    return {"status": "cancelled", "appointment_id": appointment_id}


def send_message(conversation_id: str, text: str) -> dict:
    """Show a reply to the patient in the chat. Side effect: the patient sees it."""
    OUTBOX.append({"channel": "chat", "conversation_id": conversation_id, "text": text})
    return {"status": "sent"}


def send_confirmation(patient_id: str, appointment_id: str) -> dict:
    """Send an SMS with the date, time, department and what to bring.

    Side effect: an SMS to the patient's phone. Returns "sent" or "failed" (V7:
    the booking still stands if the SMS fails).
    """
    patient, appt = PATIENTS.get(patient_id), APPOINTMENTS.get(appointment_id)
    if patient is None or appt is None:
        return {"status": "failed", "reason": "unknown patient or appointment"}
    slot = SCHEDULE[appt["slot_id"]]
    text = (f"Polyclinic: your {appt['department']} appointment is on {slot['start']} "
            f"with {slot['doctor']}. Ref {appointment_id}. Please bring your clinic "
            f"card and any medicines you take.")
    OUTBOX.append({"channel": "sms", "to": patient["phone"], "text": text})
    return {"status": "sent", "to": patient["phone"]}


def alert_staff(conversation_id: str, reason: str, message_excerpt: str) -> dict:
    """Page the triage nurse on duty. The safety action for goal G33.

    Never waits for approval. Writes to staff_alerts (health information: keep the
    excerpt short). Returns the alert id. The acknowledgement is NOT returned here:
    it arrives later as a separate percept (see acknowledge_alert).
    """
    alert = {"alert_id": _next_id("AL"), "conversation_id": conversation_id,
             "reason": reason, "excerpt": message_excerpt[:200],
             "acknowledged_by": None}
    STAFF_ALERTS.append(alert)
    return {"status": "alerted", "alert_id": alert["alert_id"]}


def acknowledge_alert(alert_id: str, staff_name: str) -> dict:
    """Fake the nurse's side: the acknowledgement event (a percept, not an agent action).

    In the real system this comes from the triage dashboard as a webhook. If it does
    not come within 5 minutes, a timer percept re-alerts the backup phone (S2 V4).
    """
    for alert in STAFF_ALERTS:
        if alert["alert_id"] == alert_id:
            alert["acknowledged_by"] = staff_name
            return {"event": "alert_acknowledged", "alert_id": alert_id,
                    "staff": staff_name}
    return {"event": "unknown_alert", "alert_id": alert_id}


def handoff_to_human(conversation_id: str, summary: str) -> dict:
    """Put the conversation in the front-desk queue; the agent stops replying (G4)."""
    return {"status": "queued", "conversation_id": conversation_id,
            "queue_position": 2, "summary": summary}


ACTIONS = {f.__name__: f for f in (
    find_patient, register_patient, check_availability, book_slot,
    reschedule_appointment, cancel_appointment, send_message, send_confirmation,
    alert_staff, handoff_to_human)}
