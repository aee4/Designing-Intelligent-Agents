# Lab 1 Step 2: temperature 0 vs temperature 1

Model: `groq/openai/gpt-oss-20b`

Question: In one sentence, what is an intelligent agent?

| Run | Temperature | Answer | Prompt tokens | Completion tokens |
|---|---|---|---|---|
| 1 | 0 | An intelligent agent is an autonomous system that perceives its environment, processes information, and takes actions to achieve its goals. | 90 | 90 |
| 2 | 0 | An intelligent agent is an autonomous system that perceives its environment, processes information, and takes actions to achieve its goals. | 90 | 90 |
| 3 | 0 | An intelligent agent is an autonomous system that perceives its environment, processes information, and takes actions to achieve its goals. | 90 | 90 |
| 1 | 1 | An intelligent agent is a system that perceives its environment, processes sensory input and information, and autonomously takes actions to achieve specified goals. | 90 | 74 |
| 2 | 1 | An intelligent agent is an entity that perceives its environment, processes that information, and takes actions to achieve its goals. | 90 | 217 |
| 3 | 1 | An intelligent agent is a system that senses its environment and takes purposeful actions to achieve goals or objectives. | 90 | 91 |

## Notes

- **Temperature 0:** all three answers were word-for-word identical, with the same token counts (90 prompt, 90 completion).
- **Temperature 1:** all three answers were different. They kept the same core idea (perceives its environment, acts to achieve goals) but changed the wording ("system" / "entity", "senses" / "perceives"). Completion tokens varied from 74 to 217.
- **Tokens:** the prompt (system + user message) costs 90 tokens every time. Completion tokens include the model's hidden reasoning tokens (`reasoning_tokens`, 37 to 184), so they are far higher than the one-sentence answer suggests.
