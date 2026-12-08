# LLM summarization: write-up

## How it works

The agent keeps its most recent turns word for word. A turn is one command plus its output. Once enough older turns have built up, a separate model call condenses them into a structured "checkpoint". The checkpoint lists what the task is, what's done, what's pending, and the state of the code and tests. That checkpoint replaces the old turns. The next summary call gets the previous checkpoint plus the new old turns, so the summary keeps rolling forward and the model only ever sees one checkpoint. The idea, from OpenHands, is that the context stops growing without bound, and the model still remembers its reasoning and actions as well as what it saw. Masking keeps the reasoning and actions but throws the outputs away. The Complexity Trap's finding is that this extra effort mostly doesn't pay off. The summary calls cost money and can't reuse the prompt cache. Summaries also hide the signs that the agent is stuck, so it keeps running for longer.

## Settings

Page numbers are for the arXiv PDF (2508.21433). The values were checked against the authors' code, [JetBrains-Research/the-complexity-trap](https://github.com/JetBrains-Research/the-complexity-trap) @ `bf15b5f`, config `default_no_demo_checkpoint_same_model_openhands_N=21_M=10.yaml`, class `SummarizeEveryNTurns` in `sweagent/agent/history_processors.py`.

| Setting | Paper's value | Page / section | What we used, and why if different |
|---|---|---|---|
| What gets summarized | Whole turns (reasoning + action + observation), never the system prompt or task | p. 4, Eq. 2; p. 5 §3.1 | Same: a turn is the `act-k` + `obs-k` pair from one step |
| Turns summarized at once (N) | 21 | p. 5 §3.2 | 21 |
| Recent turns kept as-is (M) | 10 | p. 5 §3.2 | 10 |
| Trigger | Turns since the last summary reach N + M | p. 5 §3.1 | Same, so summaries happen at steps 31, 52, 73, … |
| Summary prompt | OpenHands-style state summary (USER_CONTEXT, COMPLETED, PENDING, CODE_STATE, TESTS, …) | p. 21, Fig. 11, App. E | Copied word for word from their config |
| Summarizer input | Problem statement (first time) or previous summary, then the turns in `<TURN-i>` blocks | p. 5, Eq. 5; p. 21 | Same format as their code |
| Old summary folded in? | Yes, the new summary is built from the last summary plus the new turns | p. 5, Eq. 5 | Yes |
| How many summaries the model sees | Only the latest ("static checkpointing") | config: `enable_static_checkpointing: true` | Only the latest |
| Role of the summary message | assistant, starting "Checkpoint for the last N turns:" | their code | Same. This means two assistant messages in a row, which OpenAI accepts and LiteLLM merges for Anthropic |
| Summarizer model | Same model as the agent | p. 5 | Same model (`gpt-4o-mini` by default) |
| Temperature | Agent 0.8, summary 0 | p. 5 | 0 for both, because our shared `LLM` always uses 0 |
| Turn limit | 250 | p. 5 | **50**, from our shared `run_agent` (see below) |
| Cost of summary calls | Counted in the instance's cost | p. 6–7 | Added to `extra_tokens` / `extra_cost` |

**The important difference: our step cap.** With `max_steps=50`, the first summary only fires at step 31, and the second would need step 52. So on our runs, **summarization fires at most once, and only on tasks that run more than 30 steps**. Any task that finishes in 30 steps or fewer behaves exactly like `full_history`. When we compare against the paper, we should report how many of the 50 runs actually triggered a summary. If we want the comparison to mean more, we could raise `max_steps` for every strategy, or test a smaller N, as the paper does in its sensitivity sweep.

## Results

| Strategy | Resolved / 50 | Avg tokens per task | Avg $ per task |
|---|---|---|---|
| full_history | | | |
| summarization | | | |

Runs that triggered a summary: __ / 50

Does the trend match the paper? If not, why do you think?

## 5 failed runs

| Task | What went wrong | Did it lose something it needed later? |
|---|---|---|
| | | |
