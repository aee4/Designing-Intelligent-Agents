# Lab 5: Beliefs and Memory: Retrieval (RAG): Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. Name the three sources of an LLM agent's beliefs and say which one can be wrong without anyone noticing.

_Your answer:_

1. **Training data**: what the model learned when it was trained. It is fixed and can be out of date.
2. **The current conversation** (short-term memory): what the user and the agent have said in this session. In our agent this is the `history` list.
3. **What the agent looks up or stored earlier** (long-term memory and retrieval): the chunks retrieved from the clinic documents for each question, plus `memory.json`.

The **training data** can be wrong without anyone noticing. Nobody can see what the model learned, it carries no date or source, and the model states an old or invented fact as confidently as a true one. A retrieved chunk at least comes with a source file we can check (that is why the agent cites `[opening_hours.md]`), and the conversation is on screen. So our answer rules tell the model to ignore what it "knows" and use only the retrieved context. A stale document in the store is a similar hidden risk, which is why a changed document must be re-ingested (`ingest.py` deletes and rebuilds the collection).

## Q2. Why do we use overlap when splitting text into chunks?

_Your answer:_

A fixed-size split cuts wherever the character count runs out, often in the middle of a sentence or between a heading and its lines. Overlap repeats the last part of each chunk (100 characters in our setup) at the start of the next one. A sentence cut at a boundary then still appears whole in one of the two chunks, and a fact keeps some of its surrounding context. In our run, `opening_hours.md-0` ends at "## Pharmacy -", but `opening_hours.md-1` starts with "only between 7:00am and 10:00am. - Saturday: 8:00am to 12:00 noon. - Sunday: closed." So the lab's Saturday and Sunday lines are in both chunks, and the pharmacy hours are complete in chunk 1. Without overlap, a question can retrieve half a fact. The cost is some repeated text, so more chunks and more tokens.

## Q3. The agent answers "The lab opens at 7am on Saturday" but no document says so. What is this failure called, and name two ways to reduce it.

_Your answer:_

It is a **hallucination**: an ungrounded answer, a claim that is not supported by the retrieved text. (It is an easy one to make: the lab opens at 7:00am on weekdays and 8:00am on Saturday, so the model may mix up two facts it was shown, or guess from general knowledge.) Ways to reduce it:

1. **Grounding rules in the prompt**: answer only from the context, cite the source file after each fact, and reply with the exact refusal sentence when the answer is not there. Citations also let a person check the claim quickly.
2. **Better retrieval**: make sure the right chunk is retrieved. This means sensible chunk size and overlap, enough chunks (k), rewriting follow-ups, and splitting two-part questions (our fix for Q8).
3. Also: a **relevance threshold** (refuse without calling the model when nothing is close enough), a low temperature, and **testing for grounding** with a question set like `tests/questions.md`. RAG reduces hallucination; it does not make it impossible.

## Q4. Why must "What about Sunday?" be rewritten before retrieval?

_Your answer:_

Retrieval embeds only the text it is given, and it has no memory of the conversation. "What about Sunday?" does not say *what* is being asked about Sunday: the lab, the OPD or the pharmacy. So its vector is vague and lands near anything that mentions Sunday. Our evidence (`evidence/step4_demo.txt`) shows this:

- **Without rewriting**, the best distance was 0.762.
- **Rewritten** using the history as "What time does the laboratory open on Sunday?", the best distance was 0.392.

In our tiny document set, both versions still reached `opening_hours.md`. But "Sunday" alone cannot tell the lab (closed) apart from the pharmacy (10am to 2pm), and in a larger document set the vague query would pull in unrelated chunks. The history lives in the prompt (short-term memory), not in the vector store, so the agent must turn the follow-up into a standalone question before it searches.
