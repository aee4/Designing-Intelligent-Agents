# Lab 1: Agents Then and Now: PEAS and Your First LLM Call: Concept Check

Answer in your own words before the Wednesday session (independent work). Your answers feed Section 2 of your lab report (Concept and classical root).

## Q1. Give the PEAS description of a self-checkout machine at a supermarket.

_Your answer:_

| PEAS | Self-checkout machine |
|---|---|
| **Performance** | Every item scanned and charged at the right price; payment taken correctly; fast checkout; unscanned items caught (low theft); few calls for staff help |
| **Environment** | The customer, the items and their barcodes, the bagging area, the payment terminal, the store's price database, a supervising staff member |
| **Actuators** | Touchscreen display and voice prompts, receipt printer, card/cash payment unit, the "call for assistance" light, pausing the transaction for staff approval |
| **Sensors** | Barcode scanner, weighing scale in the bagging area, touchscreen input, card reader and cash acceptor (and a camera on some machines) |

The weighing scale is the interesting sensor. The machine cannot see what is in the bag, so it compares the weight it expects from the scanned item with the weight it measures. This shows the environment is only partially observable.

## Q2. Is the Campus Info Bot's environment episodic or sequential? Justify your answer using what the bot needs to remember.

_Your answer:_

**Sequential.** In an episodic environment each turn would stand alone, but the Campus Info Bot's next reply depends on earlier turns. If a student says "I'm a Level 100 student" and later asks "who advises students at my level?", the bot must remember the level to answer correctly. Follow-up questions like "which room was that again?" or "when are *her* office hours?" only make sense with the earlier turns. My five-turn test (`evidence/conversation.txt`) shows this: the bot used the student's name, level and the adviser it had named two turns earlier. That is why `campus_bot.py` sends the whole history to the model every turn.

## Q3. Which part of an LLM agent plays the role of the percept sequence?

_Your answer:_

The **`messages` list** sent to the model on every turn: the user's messages and the bot's earlier replies (and, from Lab 2, tool results). It holds everything the agent has perceived so far. The model has no memory between calls, so the code must resend this list each time. If we sent only the latest message, the agent would lose its percept sequence and forget the conversation.

## Q4. An agent gives a wrong office location because its facts block was out of date. Was it irrational? Explain.

_Your answer:_

**No. It was wrong, but not irrational.** A rational agent chooses the action that maximises the expected performance measure *given its percept sequence and its built-in knowledge*. The facts block was its built-in knowledge, and it answered correctly from it. Rational does not mean all-knowing: the agent had no way to know the facts were out of date. The fault is in the knowledge it was given, so the fix is to update `facts.md` (which is why the facts are kept in a separate file), not to blame the agent's reasoning. It *would* be irrational if the correct location was in its facts and it still gave the wrong one, or if it ignored a percept telling it the office had moved (for example, the student saying "that office moved last week").
