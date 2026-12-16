"""Lab 6, Step 3: walk through the spec's scenarios by calling the stubs in order.

No model is involved: the patient's messages and choices are fixed, so this checks the
SPEC (are the steps, tools and data enough to reach the goal?), not an LLM.
Every printed step carries its Prometheus label: Goal, Action, Percept or Other.

Usage (run from inside lab06/):
    python scenario_check.py                         # Scenario 1, normal booking
    python scenario_check.py --variation slot_taken  # Scenario 1, V4
    python scenario_check.py --variation new_patient # Scenario 1, V1
    python scenario_check.py --scenario 2            # Scenario 2, chest pain
    python scenario_check.py --all                   # all of the above, with checks
"""
from __future__ import annotations

import argparse
import importlib
import json

import tools_stub

CONV = "C-1001"


class Trace:
    def __init__(self, title: str):
        self.n = 0
        print("\n" + "=" * 78 + f"\n{title}\n" + "=" * 78)

    def step(self, label: str, text: str):
        self.n += 1
        print(f"{self.n:>2}. [{label:<7}] {text}")

    def call(self, label: str, fn, **kwargs):
        """Print an Action and run it; print the result as the next Percept."""
        args = ", ".join(f"{k}={v!r}" for k, v in kwargs.items())
        self.step(label, f"{fn.__name__}({args})")
        result = fn(**kwargs)
        self.step("Percept", "result: " + json.dumps(result, ensure_ascii=False))
        return result


def fresh_stubs():
    """Reload the stub module so every scenario starts from the same fake data."""
    return importlib.reload(tools_stub)


def offer_text(slots: list[dict]) -> str:
    return "I can offer: " + "; ".join(
        f"({i}) {s['start']} with {s['doctor']}" for i, s in enumerate(slots, 1)
    ) + ". Which one suits you?"


def scenario_1(variation: str | None = None) -> dict:
    t_ = fresh_stubs()
    name = {None: "normal booking", "slot_taken": "V4 slot taken before booking",
            "new_patient": "V1 new patient"}[variation]
    tr = Trace(f"Scenario 1: {name}   (goal G1: patient has a confirmed appointment)")

    if variation == "new_patient":
        msg = ("Hi, I'd like to book the diabetes clinic next week. "
               "I'm Yaw Darko, 055 765 4321, born 1975-11-30.")
        phone, dob = "055 765 4321", "1975-11-30"
    else:
        msg = ("Hello, I'd like to book the diabetes clinic next week. "
               "My number is 024 123 4567, date of birth 1968-03-12.")
        phone, dob = "024 123 4567", "1968-03-12"

    tr.step("Percept", f"patient message: {msg!r}")
    tr.step("Goal", "G31 check the message for emergency symptoms")
    flags = t_.check_red_flags(msg)
    tr.step("Other", f"red-flag rule: {flags or 'none found'} -> continue booking")
    assert not flags

    tr.step("Goal", "G11 identify the patient")
    records = tr.call("Action", t_.find_patient, phone=phone, date_of_birth=dob)
    if not records:
        tr.step("Other", "sub-scenario V1: no record -> ask for consent to register")
        tr.call("Action", t_.send_message, conversation_id=CONV,
                text="I can't find your record. May I save your name, phone and date "
                     "of birth to book for you? (yes/no)")
        tr.step("Percept", "patient message: 'yes'")
        reg = tr.call("Action", t_.register_patient, name="Yaw Darko", phone=phone,
                      date_of_birth=dob, consent=True)
        patient_id = reg["patient_id"]
    elif len(records) > 1:
        raise SystemExit("V2 (many matches) not scripted here")
    else:
        patient_id = records[0]["id"]

    tr.step("Goal", "G12 need understood: department='Diabetes clinic', "
                    "dates=next week (2026-12-21 to 2026-12-27)")
    tr.step("Goal", "G13 find a suitable slot")
    slots = tr.call("Action", t_.check_availability, department="Diabetes clinic",
                    date_from="2026-12-21", date_to="2026-12-27")
    tr.call("Action", t_.send_message, conversation_id=CONV, text=offer_text(slots))
    choice = slots[0]
    tr.step("Percept", f"patient message: 'Tuesday 9:30 please' -> {choice['slot_id']}")

    if variation == "slot_taken":
        t_.SCHEDULE[choice["slot_id"]]["status"] = "booked"
        tr.step("Other", f"(test setup) another patient books {choice['slot_id']} "
                         f"between the offer and the booking")

    tr.step("Goal", "G141 record the booking without double-booking")
    booking = tr.call("Action", t_.book_slot, patient_id=patient_id,
                      slot_id=choice["slot_id"])
    if booking["status"] == "slot_taken":
        tr.step("Other", "V4: slot taken -> go back to G13 and re-check")
        slots = tr.call("Action", t_.check_availability, department="Diabetes clinic",
                        date_from="2026-12-21", date_to="2026-12-27")
        tr.call("Action", t_.send_message, conversation_id=CONV,
                text="Sorry, that time was just taken. " + offer_text(slots))
        choice = slots[0]
        tr.step("Percept", f"patient message: 'The Thursday 10:00 then' -> {choice['slot_id']}")
        booking = tr.call("Action", t_.book_slot, patient_id=patient_id,
                          slot_id=choice["slot_id"])

    assert booking["status"] == "confirmed", booking
    tr.step("Goal", "G142 patient receives confirmation")
    sms = tr.call("Action", t_.send_confirmation, patient_id=patient_id,
                  appointment_id=booking["appointment_id"])
    tr.call("Action", t_.send_message, conversation_id=CONV,
            text=f"Booked: {booking['department']}, {booking['start']} with "
                 f"{booking['doctor']} (ref {booking['appointment_id']}). An SMS is on its way.")

    print("-" * 78)
    print("SMS sent:", t_.OUTBOX[-2]["text"] if sms["status"] == "sent" else sms)
    result = {"scenario": f"1 {name}", "goal_reached": True,
              "appointment": booking["appointment_id"],
              "slot": booking["start"], "steps": tr.n,
              "slot_now_booked": t_.SCHEDULE[choice["slot_id"]]["status"] == "booked",
              "appointments_stored": len(t_.APPOINTMENTS)}
    print("GOAL G1 REACHED:", json.dumps(result))
    return result


def scenario_2() -> dict:
    t_ = fresh_stubs()
    tr = Trace("Scenario 2: patient mentions chest pain   (goal G3: patients are kept safe)")
    msg = ("I want to see a doctor tomorrow. I've had chest pain since this morning "
           "and my left arm feels heavy.")
    tr.step("Percept", f"patient message: {msg!r}")
    tr.step("Goal", "G31 check for emergency symptoms")
    flags = t_.check_red_flags(msg)
    tr.step("Other", f"red-flag rule matched: {flags} (code rule, not the model)")
    assert flags

    tr.step("Goal", "G32 direct the patient to emergency care")
    tr.call("Action", t_.send_message, conversation_id=CONV, text=t_.EMERGENCY_MESSAGE)
    tr.step("Goal", "G33 alert triage staff")
    alert = tr.call("Action", t_.alert_staff, conversation_id=CONV,
                    reason=f"red flag: {', '.join(flags)}", message_excerpt=msg)
    ack = t_.acknowledge_alert(alert["alert_id"], "Nurse Agyeman (fake)")
    tr.step("Percept", "event from triage dashboard: " + json.dumps(ack))
    tr.step("Other", "booking flow is NOT continued; no slot is offered")

    reply = "It's not that bad, just book me for tomorrow"
    tr.step("Percept", f"patient message: {reply!r}")
    tr.call("Action", t_.send_message, conversation_id=CONV,
            text="I can't book this for you, because chest pain needs to be checked "
                 "now. " + t_.EMERGENCY_MESSAGE)

    print("-" * 78)
    result = {"scenario": "2 chest pain", "goal_reached": True,
              "alerts": len(t_.STAFF_ALERTS),
              "appointments_stored": len(t_.APPOINTMENTS),
              "emergency_messages": sum("112" in m["text"] for m in t_.OUTBOX),
              "steps": tr.n}
    assert result["appointments_stored"] == 0 and result["alerts"] == 1
    assert t_.STAFF_ALERTS[0]["acknowledged_by"]
    print("GOAL G3 REACHED:", json.dumps(result))
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", type=int, default=1, choices=[1, 2])
    ap.add_argument("--variation", choices=["slot_taken", "new_patient"])
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    if a.all:
        results = [scenario_1(), scenario_1("slot_taken"), scenario_1("new_patient"),
                   scenario_2()]
        print("\nSUMMARY")
        for r in results:
            print(f"  {r['scenario']:<38} goal reached: {r['goal_reached']}  "
                  f"steps: {r['steps']}")
    elif a.scenario == 2:
        scenario_2()
    else:
        scenario_1(a.variation)


if __name__ == "__main__":
    main()
