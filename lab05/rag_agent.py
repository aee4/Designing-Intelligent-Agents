"""Lab 5, Steps 3-5: a retrieval (RAG) help-desk agent for the fictional Asempa Community Clinic.

Pipeline for each question:
    question --rewrite (uses history; splits two-part questions)--> standalone question(s)
             --retrieve (Chroma, k chunks per question, merged)-->
    context + history + long-term memory + question --generate--> cited answer, or the refusal

Where the agent's beliefs come from (BDI):
    - training data of the model     (fixed, may be out of date: the rules forbid using it)
    - short-term memory: `history`   (this conversation only, a Python list)
    - long-term memory: memory.json  (one stored preference per user, loaded at session start)
    - retrieved chunks               (fresh for every question, from docs/ via ingest.py)

Usage (run from inside lab05/, after `python ingest.py`):
    python rag_agent.py retrieve "What time does the lab open on Saturday?"   # Step 3
    python rag_agent.py demo [--user ama]       # Step 4: Saturday, "What about Sunday?", a refusal
    python rag_agent.py chat [--user kofi]      # talk to it; /pref <value> saves your language
    python rag_agent.py test [--collection clinic_250] [--k 3] [--threshold 0.9] [--no-decompose] [--only 7,8]
                                                # Step 5 / tuning: the ten questions in tests/questions.md
"""
import argparse
import json
import os
import re
import sys
import time
import warnings
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from litellm import (APIConnectionError, APIError, BadRequestError, RateLimitError,
                     completion)

warnings.filterwarnings("ignore", message="Pydantic serializer warnings")  # harmless litellm noise
load_dotenv()
MODEL = os.getenv("LLM_MODEL")
HERE = Path(__file__).parent
DB_PATH = HERE / "db"
EVIDENCE = HERE / "evidence"
MEMORY_FILE = HERE / "memory.json"
QUESTIONS_FILE = HERE / "tests" / "questions.md"

REFUSAL = "I don't have that information. Please call the clinic."


# ---------------------------------------------------------------- model helper (as in Lab 4)
def llm(system: str, user: str, retries: int = 5) -> str:
    """One model call at temperature 0. Waits and retries on the Groq free-tier rate
    limit, and asks again on an empty reply (gpt-oss sometimes returns no text)."""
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
            if attempt >= 1:
                raise
        except (APIConnectionError, APIError) as e:
            if attempt == retries:
                raise
            print(f"  [connection problem ({type(e).__name__}); retrying in 5s]")
            time.sleep(5)
    return ""


# ---------------------------------------------------------------- Step 3: retrieve
_collections: dict = {}


def get_collection(name: str = "clinic"):
    if name not in _collections:
        client = chromadb.PersistentClient(path=str(DB_PATH))
        _collections[name] = client.get_collection(name)   # fails if ingest.py was not run
    return _collections[name]


def retrieve(question: str, k: int = 3, collection: str = "clinic") -> list[dict]:
    """The k chunks nearest to the question: text, source file and cosine distance."""
    res = get_collection(collection).query(query_texts=[question], n_results=k)
    return [
        {"text": doc, "source": meta["source"], "id": cid, "distance": round(dist, 3)}
        for doc, meta, cid, dist in zip(res["documents"][0], res["metadatas"][0],
                                        res["ids"][0], res["distances"][0])
    ]


def show_chunks(chunks: list[dict]) -> str:
    lines = []
    for rank, c in enumerate(chunks, 1):
        lines.append(f"#{rank}  {c['id']}  distance={c['distance']}")
        lines.append("    " + c["text"].replace("\n", "\n    "))
    return "\n".join(lines)


# ---------------------------------------------------------------- Step 4: rewrite, then answer
REWRITE_PROMPT = """You rewrite a patient's latest message to a clinic help desk as standalone search questions.
Use the conversation history only to fill in what the latest message leaves out
(for example "What about Sunday?" after a question about the laboratory on Saturday
becomes "What time does the laboratory open on Sunday?").
If the message asks about two or more different things, write one standalone question for each
thing, one per line (at most 3 lines). Otherwise write exactly one line.
If the latest message is already one complete question, return it unchanged.
Do not answer. Output only the question(s), with no numbering or other text."""

ANSWER_PROMPT = f"""You are the help-desk assistant of Asempa Community Clinic. You answer patients' questions
about opening hours, services, NHIS and payment, appointments and how to prepare for laboratory tests.

Rules:
1. Answer ONLY from the CONTEXT below. Do not use anything you know from elsewhere, and do not guess,
   assume or work out facts that the CONTEXT does not state.
2. After every sentence that states a fact, cite the source file in square brackets, exactly as it
   is written in the CONTEXT, for example [opening_hours.md]. Use plain ASCII square brackets [ ],
   never 【 】 or other brackets. Cite two files if you used two.
3. If the CONTEXT does not contain the answer, reply exactly:
   {REFUSAL}
   and nothing else. If it answers only part of the question, answer that part with citations
   and say that you don't have information about the rest.
4. Use HISTORY only to understand what the patient means; facts must still come from the CONTEXT.
5. Be short and clear (one to four sentences). Never give a diagnosis or medical advice beyond
   what the CONTEXT says; for an emergency, repeat what the CONTEXT says to do.
6. If a PATIENT PREFERENCE gives a language, answer in that language but keep the file names in
   the citations unchanged. The refusal sentence is always given exactly as written above."""


def format_history(history: list[dict], turns: int = 3) -> str:
    recent = history[-2 * turns:]
    return "\n".join(f"{'Patient' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
                     for m in recent) or "(none)"


MULTI_PART = re.compile(r"\band\b|\balso\b|\?.+\?", re.I)


def rewrite(question: str, history: list[dict], decompose: bool = True) -> list[str]:
    """Turn the latest message into standalone question(s) that can be retrieved on their own.
    Follow-ups are resolved with the history (Step 4). Two-part questions are split into one
    question per part (the fix for run 1/2 Q8, where one query missed the second document)."""
    needs_split = decompose and MULTI_PART.search(question)
    if not history and not needs_split:
        return [question]                     # nothing to resolve: save a model call
    user = (f"HISTORY:\n{format_history(history)}\n\n" if history else "") + f"LATEST MESSAGE: {question}"
    lines = [re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", l).strip().strip('"')
             for l in llm(REWRITE_PROMPT, user).splitlines()]
    lines = [l for l in lines if l][:3 if decompose else 1]
    return lines or [question]


def retrieve_all(queries: list[str], k: int, collection: str) -> list[dict]:
    """k chunks for each query, merged (a chunk found twice keeps its best distance)."""
    best: dict[str, dict] = {}
    for q in queries:
        for c in retrieve(q, k, collection):
            if c["id"] not in best or c["distance"] < best[c["id"]]["distance"]:
                best[c["id"]] = c
    return sorted(best.values(), key=lambda c: c["distance"])


def build_prompt(question: str, chunks: list[dict], history: list[dict], preference: str | None) -> str:
    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in chunks)
    parts = [f"CONTEXT:\n{context}", f"HISTORY:\n{format_history(history)}"]
    if preference:
        parts.append(f"PATIENT PREFERENCE (long-term memory): {preference}")
    parts.append(f"QUESTION: {question}")
    return "\n\n".join(parts)


def normalise_citations(answer: str) -> str:
    """gpt-oss sometimes cites with its own 【file.md】 brackets (run 1, Q7); turn them into [file.md]."""
    return re.sub(r"【\s*([^【】]+?)\s*】", r"[\1]", answer)


def cited_sources(answer: str) -> list[str]:
    return sorted(set(re.findall(r"\[([\w.-]+\.(?:md|txt))\]", answer)))


class ClinicAgent:
    def __init__(self, user: str | None = None, k: int = 3, collection: str = "clinic",
                 threshold: float | None = None, decompose: bool = True):
        self.user, self.k, self.collection, self.threshold = user, k, collection, threshold
        self.decompose = decompose
        self.history: list[dict] = []                       # short-term memory
        self.preference = load_preference(user)             # long-term memory

    def ask(self, question: str) -> dict:
        queries = rewrite(question, self.history, self.decompose)
        standalone = " | ".join(queries)
        chunks = retrieve_all(queries, self.k, self.collection)
        if self.threshold is not None and chunks and chunks[0]["distance"] > self.threshold:
            answer = REFUSAL                                 # stretch: refuse without a model call
            model_called = False
        else:
            answer = llm(ANSWER_PROMPT, build_prompt(question if not self.history else " ".join(queries),
                                                     chunks, self.history, self.preference))
            answer = normalise_citations(answer)
            model_called = True
        self.history += [{"role": "user", "content": question},
                         {"role": "assistant", "content": answer}]
        return {"question": question, "standalone": standalone, "queries": queries, "chunks": chunks,
                "answer": answer, "cited": cited_sources(answer), "model_called": model_called}


# ---------------------------------------------------------------- long-term memory
def load_memory() -> dict:
    if MEMORY_FILE.exists():
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    return {"users": {}}


def load_preference(user: str | None) -> str | None:
    """One preference per user (preferred language). Nothing else about the patient is stored."""
    if not user:
        return None
    lang = load_memory().get("users", {}).get(user, {}).get("preferred_language")
    return f"preferred language = {lang}" if lang else None


def save_preference(user: str, language: str) -> None:
    mem = load_memory()
    mem.setdefault("users", {})[user] = {"preferred_language": language}   # overwrite: one per user
    MEMORY_FILE.write_text(json.dumps(mem, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- commands
def print_turn(r: dict, out: list[str]) -> None:
    lines = [f"\nPATIENT: {r['question']}"]
    if r["standalone"] != r["question"]:
        lines.append(f"  rewritten for retrieval: {r['standalone']}")
    lines.append("  retrieved: " + ", ".join(f"{c['id']} ({c['distance']})" for c in r["chunks"]))
    lines.append(f"ASSISTANT: {r['answer']}")
    text = "\n".join(lines)
    print(text)
    out.append(text)


def cmd_retrieve(question: str, k: int, collection: str) -> None:
    text = f"Question: {question}\nTop {k} chunks from collection '{collection}':\n\n" \
           + show_chunks(retrieve(question, k, collection))
    print(text)
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / "step3_retrieve.txt").write_text(text + "\n", encoding="utf-8")


def cmd_demo(user: str | None, k: int) -> None:
    """Step 4 checkpoint: a cited answer, a working follow-up, a refusal."""
    out = [f"model={MODEL}  k={k}  user={user or '(none)'}  "
           f"long-term memory: {load_preference(user) or '(nothing stored)'}"]
    print(out[0])
    agent = ClinicAgent(user=user, k=k)
    for q in ["What time does the lab open on Saturday?",
              "What about Sunday?",
              "Does the clinic have a dentist?"]:
        print_turn(agent.ask(q), out)
    # the same follow-up WITHOUT the rewrite step, to show why it is needed
    raw = retrieve("What about Sunday?", k)
    text = ("\n\n--- For comparison: 'What about Sunday?' retrieved WITHOUT rewriting ---\n"
            + show_chunks(raw))
    print(text)
    out.append(text)
    EVIDENCE.mkdir(exist_ok=True)
    name = f"step4_demo_{user}.txt" if user else "step4_demo.txt"
    (EVIDENCE / name).write_text("\n".join(out) + "\n", encoding="utf-8")


def cmd_chat(user: str | None, k: int) -> None:
    agent = ClinicAgent(user=user, k=k)
    print(f"Asempa Clinic help desk. Long-term memory: {agent.preference or '(nothing stored)'}")
    print("Type a question, '/pref <language>' to save your preferred language, or 'quit'.")
    while True:
        try:
            q = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in ("quit", "exit", ""):
            break
        if q.startswith("/pref"):
            if not user:
                print("Start with --user <name> to save a preference.")
                continue
            save_preference(user, q[5:].strip() or "English")
            agent.preference = load_preference(user)
            print(f"Saved. ({agent.preference})")
            continue
        r = agent.ask(q)
        if r["standalone"] != q:
            print(f"  (searching for: {r['standalone']})")
        print("Assistant:", r["answer"])


def load_questions() -> list[dict]:
    """Rows of the table in tests/questions.md: | # | Type | Question | Expected answer | Expected source(s) |"""
    rows = []
    for line in QUESTIONS_FILE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0].isdigit():
            rows.append({"n": int(cells[0]), "type": cells[1], "question": cells[2],
                         "expected": cells[3], "expected_sources": cells[4]})
    return rows


def cmd_test(k: int, collection: str, threshold: float | None, only: set[int] | None,
             decompose: bool = True) -> None:
    tag = (f"{collection}_k{k}" + (f"_t{threshold}" if threshold is not None else "")
           + ("" if decompose else "_nodecomp"))
    results, out = [], [f"model={MODEL}  collection={collection}  k={k}  threshold={threshold}  decompose={decompose}"]
    print(out[0])
    for q in load_questions():
        if only and q["n"] not in only:
            continue
        agent = ClinicAgent(k=k, collection=collection, threshold=threshold,
                            decompose=decompose)                   # fresh: no history
        r = agent.ask(q["question"])
        r = {**q, **r, "chunks": [{k_: c[k_] for k_ in ("id", "source", "distance")} for c in r["chunks"]]}
        results.append(r)
        text = (f"\nQ{q['n']} ({q['type']}): {q['question']}\n"
                f"  expected: {q['expected']}  [{q['expected_sources']}]\n"
                + (f"  search questions: {r['queries']}\n" if r["queries"] != [q["question"]] else "")
                + f"  retrieved: " + ", ".join(f"{c['id']} ({c['distance']})" for c in r["chunks"]) +
                f"\n  model called: {r['model_called']}\n  ANSWER: {r['answer']}\n  cited: {r['cited']}")
        print(text)
        out.append(text)
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / f"raw_{tag}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (EVIDENCE / f"raw_{tag}.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n",
                                              encoding="utf-8")
    print(f"\nsaved evidence/raw_{tag}.txt and .json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["retrieve", "demo", "chat", "test"])
    ap.add_argument("question", nargs="?", default="What time does the lab open on Saturday?")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--collection", default="clinic")
    ap.add_argument("--user")
    ap.add_argument("--threshold", type=float, help="refuse without a model call if best distance > this")
    ap.add_argument("--only", help="test only these question numbers, e.g. 1,4,9")
    ap.add_argument("--no-decompose", action="store_true", help="one search query per question (runs 1-2)")
    args = ap.parse_args()
    if args.command == "retrieve":
        cmd_retrieve(args.question, args.k, args.collection)
    elif args.command == "demo":
        cmd_demo(args.user, args.k)
    elif args.command == "chat":
        cmd_chat(args.user, args.k)
    else:
        only = {int(x) for x in args.only.split(",")} if args.only else None
        cmd_test(args.k, args.collection, args.threshold, only, not args.no_decompose)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
