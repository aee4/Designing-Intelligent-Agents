"""Lab 4: NetLink Ghana complaint workflow in LangGraph.

The graph (the designer fixes the steps; the model only fills each one in):

                  +--> classify --+
    complaint --> |               +--> join --> billing | network | account | other
                  +--> sentiment -+                            |
                                                               v
                                        draft (uses SKILL.md) --> check --PASS--> END
                                                                    |
                                                         FAIL (once) --> revise --> check

Patterns: parallelisation (classify + sentiment), routing (the four team
nodes), prompt chaining (draft -> check) and evaluator-optimizer (check ->
revise -> check, capped at MAX_REVISIONS).

Usage (run from inside lab04/):
    python workflow.py step1            # Step 1: classify + sentiment on the 3 samples
    python workflow.py graph            # Step 2: save the Mermaid graph
    python workflow.py samples          # Steps 2-4: the 3 samples end to end (skill on)
    python workflow.py forced-fail      # Step 3: weak draft prompt, so check fails and revise fixes it
    python workflow.py compare [tag] [both|skill|baseline] [cases]
                                        # Step 5: 8 test complaints, with and without the skill
                                        # e.g. compare v2 skill 1-8
    python workflow.py "complaint text" # one complaint end to end
"""
import os
import operator
import re
import sys
import zlib
from datetime import date
import time
import warnings
from pathlib import Path
from typing import Annotated, TypedDict

from dotenv import load_dotenv
from litellm import (APIConnectionError, APIError, BadRequestError, RateLimitError,
                     completion)
from langgraph.graph import END, START, StateGraph

warnings.filterwarnings("ignore", message="Pydantic serializer warnings")  # harmless litellm noise
load_dotenv()
MODEL = os.getenv("LLM_MODEL")
HERE = Path(__file__).parent
EVIDENCE = HERE / "evidence"
SKILL_DIR = HERE / "skills" / "complaint-reply"

USE_SKILL = True      # False = baseline: draft without SKILL.md and the policy
WEAK_DRAFT = False    # True = deliberately poor draft prompt, to force a FAIL (Step 3)
MAX_REVISIONS = 1     # the evaluator-optimizer loop is always capped

CATEGORIES = ("billing", "network", "account", "other")
SENTIMENTS = ("positive", "neutral", "negative", "angry")


class State(TypedDict, total=False):
    complaint: str
    category: str
    sentiment: str
    team: str
    next_steps: str
    draft: str        # the first draft, kept so Step 5 can judge the skill on its own
    reply: str
    verdict: str
    revisions: int
    ticket: str       # assigned by code, not by the model (see new_ticket)
    verdicts: Annotated[list, operator.add]   # every check verdict, in order


# ---------------------------------------------------------------- model helper
def llm(system: str, user: str, retries: int = 5) -> str:
    """One model call at temperature 0. Waits and retries on the Groq free-tier
    rate limit, and retries once on an empty reply (gpt-oss sometimes spends all
    its tokens on hidden reasoning and returns no text)."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for attempt in range(retries + 1):
        try:
            r = completion(model=MODEL, temperature=0, messages=messages)
            text = (r.choices[0].message.content or "").strip()
            if text or attempt >= 2:
                return text
            print("  [empty reply; asking again]")
        except RateLimitError as e:
            if attempt == retries:
                raise
            m = re.search(r"try again in ([\d.]+)s", str(e))
            wait = (float(m.group(1)) if m else 10) + 2
            print(f"  [rate limited; waiting {wait:.0f}s]")
            time.sleep(wait)
        except BadRequestError:
            # e.g. gpt-oss tried a native tool call; ask once more
            if attempt >= 1:
                raise
        except (APIConnectionError, APIError) as e:
            # dropped connection or a 5xx from Groq: wait a little and try again
            if attempt == retries:
                raise
            print(f"  [connection problem ({type(e).__name__}); retrying in 5s]")
            time.sleep(5)
    return ""


def first_label(text: str, labels) -> str | None:
    """Return the first allowed label that appears as a word in the model's answer."""
    words = re.findall(r"[a-z]+", text.lower())
    return next((w for w in words if w in labels), None)


# ---------------------------------------------------------------- Step 1
CLASSIFY_PROMPT = """You classify customer complaints for NetLink Ghana, an internet service provider.
Answer with exactly one word from this list:
- billing: charges, payments, refunds, prices, invoices, Mobile Money payments
- network: no internet, slow speed, outages, dropping connection, router or line faults
- account: moving address, changing name or phone number, plan changes, cancelling
- other: anything else, including praise, general questions and suggestions
If a message has several issues, choose the one the customer is most upset about.
Answer with the single word only."""

SENTIMENT_PROMPT = """You judge the sentiment of a customer message to an internet service provider.
Answer with exactly one word:
- positive: pleased, thankful or praising
- neutral: a calm request or question
- negative: unhappy or frustrated but polite
- angry: shouting, insults, threats or very strong frustration
Answer with the single word only."""


def classify(state: State) -> dict:
    answer = llm(CLASSIFY_PROMPT, state["complaint"])
    return {"category": first_label(answer, CATEGORIES) or "other"}


def sentiment(state: State) -> dict:
    answer = llm(SENTIMENT_PROMPT, state["complaint"])
    return {"sentiment": first_label(answer, SENTIMENTS) or "neutral"}


# ---------------------------------------------------------------- Step 2
# One small node per team: no model call, just the team and its next steps.
def billing(state: State) -> dict:
    return {"team": "Billing",
            "next_steps": "Billing team reviews the account and the charges within 5 working days; "
                          "any confirmed overcharge is refunded within 7 working days."}


def network(state: State) -> dict:
    return {"team": "Network Operations",
            "next_steps": "Network team checks the line and area; a technician contacts the "
                          "customer within 48 hours; target fix time 72 hours."}


def account(state: State) -> dict:
    return {"team": "Accounts",
            "next_steps": "Accounts team processes the change; address transfers take 5 working "
                          "days in Greater Accra; phone or name changes need Ghana Card verification."}


def other(state: State) -> dict:
    return {"team": "Customer Care",
            "next_steps": "Customer Care reads the message and passes it to the right person; "
                          "reply within 2 working days if action is needed."}


# ---------------------------------------------------------------- Steps 3 and 4
def load_skill() -> str:
    """SKILL.md plus its reference and example files, for the system message."""
    parts = [(SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")]
    for sub in ("references/policy.md", "examples/good_reply.md"):
        parts.append(f"\n\n===== {sub} =====\n" + (SKILL_DIR / sub).read_text(encoding="utf-8"))
    return "".join(parts)


BASELINE_SYSTEM = "You are a customer service assistant for NetLink Ghana, an internet service provider. Write a reply to the customer."
WEAK_SYSTEM = ("Reply to the customer in one short sentence. Do not apologise and do not "
               "mention any ticket or reference number.")


def draft_system() -> str:
    if WEAK_DRAFT:
        return WEAK_SYSTEM
    if USE_SKILL:
        return ("You are NetLink Ghana's customer reply writer. Follow this skill exactly.\n\n"
                + load_skill())
    return BASELINE_SYSTEM


def new_ticket(complaint: str) -> str:
    """Ticket numbers come from code. In the v1 run the model invented them and
    copied NL-2026-0412/0413 from the example into every reply. The same
    complaint always gets the same number, so runs are repeatable."""
    return f"NL-{date.today().year}-{zlib.crc32(complaint.encode()) % 10000:04d}"


def case_details(state: State) -> str:
    return (f"Complaint: {state['complaint']}\nTicket number: {state['ticket']}\n"
            f"Category: {state['category']}\nSentiment: {state['sentiment']}\n"
            f"Team: {state['team']}\nTeam next steps: {state['next_steps']}")


def draft(state: State) -> dict:
    state = {**state, "ticket": new_ticket(state["complaint"])}
    reply = llm(draft_system(), case_details(state) + "\n\nWrite the reply to the customer.")
    return {"ticket": state["ticket"], "draft": reply, "reply": reply, "revisions": 0}


CHECK_PROMPT = """You check a customer service reply before it is sent.
Does the reply include ALL three of:
1. an apology (or, if the message was praise, a thank-you),
2. a ticket number,
3. a next step for the customer?
Answer on one line: PASS, or FAIL followed by a short reason naming what is missing."""


def check(state: State) -> dict:
    answer = llm(CHECK_PROMPT, f"Customer message: {state['complaint']}\n\nReply:\n{state['reply']}")
    verdict = answer.strip() or "FAIL: the checker returned no answer"
    return {"verdict": verdict, "verdicts": [verdict]}


def revise(state: State) -> dict:
    system = BASELINE_SYSTEM
    if USE_SKILL:
        system = ("You are NetLink Ghana's customer reply writer. Follow this skill exactly.\n\n"
                  + load_skill())
    user = (case_details(state) + f"\n\nCurrent reply:\n{state['reply']}\n\n"
            f"A reviewer rejected it: {state['verdict']}\n"
            "Rewrite the reply so it fixes this problem. Output only the new reply.")
    return {"reply": llm(system, user), "revisions": state.get("revisions", 0) + 1}


def after_check(state: State) -> str:
    failed = state["verdict"].upper().startswith("FAIL")
    return "revise" if failed and state.get("revisions", 0) < MAX_REVISIONS else END


# ---------------------------------------------------------------- the graph
def build():
    g = StateGraph(State)
    for name, fn in [("classify", classify), ("sentiment", sentiment),
                     ("join", lambda s: {}), ("billing", billing), ("network", network),
                     ("account", account), ("other", other),
                     ("draft", draft), ("check", check), ("revise", revise)]:
        g.add_node(name, fn)
    g.add_edge(START, "classify")
    g.add_edge(START, "sentiment")
    g.add_edge(["classify", "sentiment"], "join")          # wait for both
    g.add_conditional_edges("join", lambda s: s["category"],
                            {c: c for c in CATEGORIES})     # routing
    for team in CATEGORIES:
        g.add_edge(team, "draft")
    g.add_edge("draft", "check")                            # chaining
    g.add_conditional_edges("check", after_check, {"revise": "revise", END: END})
    g.add_edge("revise", "check")                           # evaluator-optimizer
    return g.compile()


app = build()


def run(complaint: str, out=print) -> State:
    """Run one complaint and print each node's update as it happens."""
    state: State = {"complaint": complaint}
    out(f"COMPLAINT: {complaint}")
    for update in app.stream(state, stream_mode="updates"):
        for node, change in update.items():
            change = change or {}
            state.update(change)
            if node in ("draft", "revise"):
                out(f"[{node}] ->\n{change.get('reply', '')}\n")
            elif change:
                out(f"[{node}] " + ", ".join(f"{k}={v}" for k, v in change.items()))
            else:
                out(f"[{node}]")
    out(f"FINAL (revisions={state.get('revisions', 0)}):\n{state.get('reply', '')}")
    return state


# ---------------------------------------------------------------- CLI modes
def read_samples():
    text = (HERE / "tests" / "sample_complaints.md").read_text(encoding="utf-8")
    return re.findall(r'^\d+\. \*\*\w+\.\*\* "(.+)"$', text, re.M)


def read_tests():
    text = (HERE / "tests" / "complaints.md").read_text(encoding="utf-8")
    return re.findall(r'^\d+\. "(.+)"$', text, re.M)


class Log:
    """Print and also collect lines for an evidence file."""
    def __init__(self):
        self.lines = []

    def __call__(self, line=""):
        print(line)
        self.lines.append(line)

    def save(self, name):
        EVIDENCE.mkdir(exist_ok=True)
        (EVIDENCE / name).write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        print(f"\nSaved evidence/{name}")


def step1():
    log = Log()
    log(f"Step 1 checkpoint: classify and sentiment called directly (model {MODEL})\n")
    for c in read_samples():
        s = {"complaint": c}
        log(f"- {c}\n  category={classify(s)['category']}  sentiment={sentiment(s)['sentiment']}\n")
    log.save("step1_labels.txt")


def graph():
    mermaid = app.get_graph().draw_mermaid()
    print(mermaid)
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / "graph.mmd").write_text(mermaid, encoding="utf-8")
    (EVIDENCE / "graph.md").write_text("# Lab 4 workflow graph (from app.get_graph().draw_mermaid())\n\n"
                                       "```mermaid\n" + mermaid + "```\n", encoding="utf-8")
    print("Saved evidence/graph.mmd and evidence/graph.md")


def samples():
    log = Log()
    log(f"The three sample complaints end to end (USE_SKILL={USE_SKILL}, model {MODEL})")
    for c in read_samples():
        log("\n" + "=" * 78)
        run(c, log)
    log.save("sample_runs.txt")


def forced_fail():
    global WEAK_DRAFT
    WEAK_DRAFT = True
    log = Log()
    log("Step 3: forced check failure. The draft prompt was temporarily weakened to:\n"
        f'  "{WEAK_SYSTEM}"\nso check should FAIL and revise should fix the reply.\n')
    run(read_samples()[1], log)
    log.save("check_revise_run.txt")


TICKET_RE = re.compile(r"\bNL-\d{4}-\d{4}\b")
TIMEFRAME_RE = re.compile(r"\b\d+\s*(working days?|days?|hours?|hrs?)\b", re.I)
APOLOGY_RE = re.compile(r"\b(sorry|apologi[sz]e|apologies)\b", re.I)


def auto_checks(reply: str) -> str:
    words = len(reply.split())
    return (f"ticket NL-YYYY-NNNN: {'yes' if TICKET_RE.search(reply) else 'NO'} | "
            f"timeframe: {'yes' if TIMEFRAME_RE.search(reply) else 'NO'} | "
            f"apology: {'yes' if APOLOGY_RE.search(reply) else 'no'} | "
            f"words: {words}")


def compare(tag="v1", modes="both", cases=None):
    """Step 5: each test complaint with the skill off (baseline) and/or on.
    modes: both | skill | baseline. cases: e.g. "4-8" to run only some cases
    (the file is saved after every case, so a rate-limit crash loses nothing)."""
    global USE_SKILL
    uses = {"both": (False, True), "skill": (True,), "baseline": (False,)}[modes]
    wanted = None
    if cases:
        a, _, b = cases.partition("-")
        wanted = range(int(a), int(b or a) + 1)
    log = Log()
    name = f"before_after_raw_{tag}.txt" + ("" if not cases else f".part{cases}")
    log(f"Step 5 before/after run, SKILL.md {tag}, model {MODEL}, modes={modes}"
        + (f", cases {cases}" if cases else ""))
    log("The first draft is the reply judged in before_after.md (it shows the skill on its own);")
    log("the check verdicts and the final reply after the evaluator-optimizer loop are shown too.")
    for i, c in enumerate(read_tests(), 1):
        if wanted and i not in wanted:
            continue
        for use in uses:
            USE_SKILL = use
            log("\n" + "=" * 78)
            log(f"CASE {i}  |  {'SKILL' if use else 'BASELINE'}")
            s = app.invoke({"complaint": c})
            log(f"complaint: {c}")
            log(f"category={s['category']}  sentiment={s['sentiment']}  team={s['team']}")
            log(f"--- first draft ({auto_checks(s['draft'])})\n{s['draft']}")
            log(f"--- check verdicts: {' -> '.join(s['verdicts'])}")
            if s.get("revisions"):
                log(f"--- final after {s['revisions']} revision ({auto_checks(s['reply'])})\n{s['reply']}")
            log.save(name)
    USE_SKILL = True


if __name__ == "__main__":
    if not MODEL:
        sys.exit("LLM_MODEL is not set. Copy .env.example to .env (see the Free Model Access Guide).")
    args = sys.argv[1:]
    if not args:
        print(__doc__)
    elif args[0] == "step1":
        step1()
    elif args[0] == "graph":
        graph()
    elif args[0] == "samples":
        samples()
    elif args[0] == "forced-fail":
        forced_fail()
    elif args[0] == "compare":
        compare(*(args[1:4] or ["v1"]))
    else:
        run(" ".join(args))
