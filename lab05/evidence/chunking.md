# Lab 5 Tuning: Chunk Size (250 / 500 / 1,000) and Number of Chunks (k)

Same ten questions, same model, overlap kept at 100 characters so that only the chunk size changes, k = 3, with question splitting on.
Commands: `python ingest.py --size 250` (or `--size 1000`), then `python rag_agent.py test --collection clinic_250` (or `clinic_1000`).

| Setting | Chunks stored | Correct | Grounded | Avg context sent to model (chars) | Best-chunk distance, answerable Qs (avg, range) | Best-chunk distance, unanswerable Qs | Raw file |
|---|---|---|---|---|---|---|---|
| size 250 | 35 | 10/10 | 10/10 | **732** | **0.422** (0.245 to 0.670) | 0.507, 0.520 | `raw_clinic_250_k3.txt` |
| size 500 (default) | 15 | 10/10 | 10/10 | 1,297 | 0.490 (0.306 to 0.797) | 0.502, 0.541 | `raw_run3_clinic_k3.txt` |
| size 1,000 | 8 | 10/10 | 10/10 | **2,333** | **0.537** (0.430 to 0.748) | 0.550, 0.568 | `raw_clinic_1000_k3.txt` |
| size 500, k = 5, no splitting | 15 | 9/10 (Q8) | 10/10 | 2,109 | 0.494 | 0.502, 0.541 | `raw_clinic_k5_nodecomp.txt` |

(Context size and distances were measured from the saved results; lower distance = closer match.)

## What changed

- **Accuracy did not change.** All three sizes answered 10/10. Our documents are tiny (900 to 1,200 characters each), so even 1,000-character chunks hold almost a whole document, and 3 chunks out of 8 cover most of the corpus. With large documents this would not hold.
- **Smaller chunks matched more precisely.** At 250 characters, the best chunk was closer to the question every time (average distance 0.42, compared with 0.49 at 500 and 0.54 at 1,000). Each small chunk is about one topic, so its vector is not diluted by other topics. Example: Q5 (ultrasound). At 250, the "services we do not provide" chunk ranked #1 (0.486). At 500, it was only #3 (0.602), behind two chunks from the appointments document.
- **Bigger chunks cost more.** At 1,000, the model received on average 3.2 times as much text as at 250 (2,333 vs 732 characters), and up to 4,030 characters for Q8. That means more tokens, which matters on the Groq free tier's daily limit. Most of that text is irrelevant to the question.
- **Small chunks have their own risk.** A 250-character chunk can lose its heading. For example, "- Saturday: 8:00am to 12:00 noon." can sit in a chunk without the "## Laboratory" heading above it. The overlap and the two neighbouring chunks saved us here, but a question could get the OPD's or the pharmacy's Saturday hours instead.
- **A 500 artefact:** the last chunk of `opening_hours.md` is only 104 characters ("to 12:00 noon. The clinic closes 30 minutes early..."). It was ranked #1 for both the Saturday and the Sunday lab question, because a short chunk embeds close to a short question. The useful chunks were #2 and #3, so k = 1 would have failed there.
- **More chunks (k = 5) is not a fix for a missed topic.** It almost doubled the context (2,109 vs 1,297 characters) but still did not retrieve the payment chunk for Q8. Splitting the question did, at k = 3.

**Choice:** keep **500 with 100 overlap and k = 3, with question splitting**. It is accurate on all ten questions at moderate cost. 250 would also be a good choice for this document set: cheaper, with sharper matches.

## Stretch: would a relevance threshold work here?

Not run as a separate test, but the recorded distances answer it. The two unanswerable questions had best distances of 0.50 to 0.54. Some answerable questions were much *further* away: Q4 "Visa card" scored 0.797 and Q6 "chest pain" scored 0.75. "Visa" and "my father" share no words with "Card payments are not accepted" or "Anyone with chest pain...".

- A threshold low enough to refuse the dentist question (below 0.50) would also refuse 3 of the 8 answerable questions (Q4 0.797, Q5 0.577, Q6 0.75).
- A threshold that keeps all answerable questions (0.80 or more) would never refuse anything.

With this small embedding model, distance alone does not separate "answerable" from "not answerable", so the refusal has to come from the model's grounding rule. A threshold would only be safe as a very high cut-off (for example 0.9) that catches completely off-topic questions and saves their model call. The code supports it (`--threshold`).
