# Lab 1 Step 3: PEAS Analysis of the Campus Info Bot

The Campus Info Bot answers new students' questions about the Department of Computer Science: where offices are, when they open and who to contact for what.

## PEAS

| PEAS | Campus Info Bot |
|---|---|
| **Performance** | Correct answers to office location, opening-hours and contact questions, taken only from the facts given; says "I don't know" and points the student to the department office when the facts don't cover a question; never claims to register, book or change anything; short, friendly replies; remembers what the student said earlier in the chat |
| **Environment** | New students chatting in a terminal; the department's offices, staff and opening hours (the facts file); the department office as the human fallback |
| **Actuators** | Send a text reply (it cannot register students, book appointments or change records) |
| **Sensors** | The student's typed messages and the conversation so far; the facts block loaded into its prompt |

## Environment properties

| Property | Classification | Justification |
|---|---|---|
| Observable | **Partially observable** | The bot sees only what the student types. It cannot see the student's records or registration status, or whether an office is actually open right now. |
| Deterministic | **Stochastic** | Students ask in unpredictable ways, and the model's own replies can vary. The same question does not always lead to the same next state. |
| Episodic | **Sequential** | Earlier turns matter: if a student says "I'm a Level 100 student" or "where is that office?", the bot must use what was said before. |
| Static | **Static** | The facts and the office layout do not change while a chat is in progress, and the world does not change while the bot is "thinking". |
| Discrete | **Discrete** | The chat is a sequence of separate turns of text, with a finite set of actions (reply or point to the office). |
| Agents | **Single-agent** | Only the bot is acting to meet its goal. The student is part of the environment, not competing with it. (With misuse, e.g. a student trying to make it "register" them, it starts to look multi-agent.) |
