# Lab 5 Notes

## Long-term memory: what this assistant must never store (Data Protection Act, 2012 (Act 843))

`memory.json` holds **one preference per user** (preferred language), loaded into the prompt at the start of each session. It must never store:

1. **Health information**: diagnoses, symptoms, test results, pregnancy or HIV status, or the reason for a visit. Under Act 843 these are special personal data (health). Processing them needs a lawful basis such as explicit consent, and a help desk that only answers general questions has no need for them. This follows the Act's minimality principle: collect only what is necessary for the purpose.
2. **Identity and insurance numbers**: NHIS numbers, Ghana Card numbers and phone numbers. They identify a person directly and could be used for fraud. The answers never depend on them (NHIS rules are the same for every member), so storing them would break purpose specification and minimality.
3. **Full conversation transcripts or anything about third parties**, for example "my father has chest pain". Short-term history is kept only in memory for the session and is discarded when it ends. The stored preference is kept only with the user's consent (`/pref` is an explicit action), and Act 843 gives users the right to have it corrected or deleted on request.

## Files and commands (run from inside `lab05/`, after `pip install -r ../requirements.txt`)

| Step | Command | Evidence |
|---|---|---|
| 1 to 2: load, split, embed, store | `python ingest.py --show opening_hours.md` | `evidence/step1_2_ingest.txt`: 3 chunks per document, 15 stored, each id is `<file>-<n>` with `source` metadata |
| 3: retrieve | `python rag_agent.py retrieve "What time does the lab open on Saturday?"` | `evidence/step3_retrieve.txt`: top 3 are all `opening_hours.md` |
| 4: grounded answer, follow-up, refusal | `python rag_agent.py demo` | `evidence/step4_demo.txt`: a cited answer; "What about Sunday?" rewritten to "What time does the laboratory open on Sunday?"; dentist question refused; the same follow-up without rewriting for comparison |
| Wednesday: long-term memory | `python rag_agent.py demo --user ama` / `python rag_agent.py chat --user <name>` then `/pref <language>` | `evidence/step4_demo_ama.txt`: Ama's stored preference (Twi) is loaded into the prompt |
| 5: ten questions | `python rag_agent.py test` | `evidence/results.md` (table), `raw_run1/2/3_*.txt` |
| Tuning | `python ingest.py --size 250` and `--size 1000`, then `python rag_agent.py test --collection clinic_250` | `evidence/chunking.md` |

`db/` (the Chroma store) is in `.gitignore`. Rebuild it with `ingest.py`.

## Part A worked example: ranking by hand vs the vector store

Question: "What time does the lab open on Saturday?" (500-character chunks of `opening_hours.md`).

- **By hand:** chunk 0 first (it has the "## Laboratory" heading *and* "Saturday: 8:00am to 12:00 noon"). Chunk 1 second (it has the Saturday line through the overlap, but no heading). Chunk 2 last (only "to 12:00 noon" and the last-Friday note).
- **Vector store:** chunk 2 (0.395), chunk 0 (0.472), chunk 1 (0.500).

The store ranked the near-empty tail chunk first. Short chunks sit close to short questions, and both mention "12:00 noon". The answer was still correct because chunks 0 and 1 were also retrieved. This is why k = 1 would be risky.

## Mapping to BDI beliefs (for the report)

| Belief source | In this agent | Updated when |
|---|---|---|
| Training data | gpt-oss-20b weights. Rule 1 of the prompt forbids using them for facts | never (fixed) |
| Short-term memory | `ClinicAgent.history` (last 3 turns go into the prompt and the rewrite) | every turn; gone when the session ends |
| Retrieved chunks | `retrieve_all()` results in the CONTEXT block | fresh for every question (belief update from percepts) |
| Long-term memory | `memory.json`, preferred language | only when the user saves `/pref` |
| Belief revision | edit a document in `docs/`, run `ingest.py` (it deletes and rebuilds the collection) | when the clinic changes a policy |

## Problems met

- **gpt-oss citation brackets:** it sometimes writes `【nhis.md】`. Fixed with a prompt rule plus `normalise_citations()` in code.
- **Two-part questions:** one query missed the second document, and k = 5 did not help. Fixed by splitting into sub-questions before retrieval (see `evidence/results.md`).
- **Twi answers are poor.** The preference is loaded and followed, but gpt-oss-20b's Twi is weak ("Lab no Saturday no 8:00am"). It also mixes in English words. A real clinic would need a model that is good in Twi, or reviewed answer templates in Twi, before offering this. The refusal sentence stays in English, as the rule says.
- **Chroma's first run** downloads the all-MiniLM-L6-v2 embedding model (about 80 MB) once.
