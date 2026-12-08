# Observation masking: write-up

Paper: *The Complexity Trap* (Lindenbauer et al. 2025, arXiv 2508.21433v3). Page numbers are from the v3 PDF.

## How it works

Every step, the agent sees its system prompt, the task, and every reasoning/action it has produced, in full. Command outputs (observations) are only shown in full for the last M = 10 turns; older ones are replaced by a short placeholder like "Previous 8 lines omitted for brevity." Observations make up most of an agent's context, so hiding old ones cuts cost a lot, and the authors argue the agent rarely needs an old output it can't just re-run. Unlike LLM-Summary it never calls a second model, so it adds no cost of its own.

## Settings

| Setting | Paper's value | Page / section | What we used, and why if different |
|---|---|---|---|
| Window size M | 10 turns | p. 6, Sec. 3.2 | 10 (repo default was 5, SWE-agent's value, p. 18) |
| What gets masked | Observations only; reasoning and actions kept in full | p. 5, Sec. 3.1 | Same |
| Placeholder text | e.g. "Previous 8 lines omitted for brevity." | p. 5, Sec. 3.1 | "Previous {N} lines omitted for brevity." (paper only gives an example) |
| Turn limit | 250 | p. 6, Sec. 3.2 | 50 (repo cap, shared by all strategies) |
| Agent temperature | 0.8 | p. 6, Sec. 3.2 | 0 (repo default) |
| Agent scaffold | SWE-agent | p. 5, Sec. 3.2 | ctxbench's own loop |
| Model(s) | Qwen3-32B, Qwen3-Coder 480B, Gemini 2.5 Flash | p. 5, Sec. 3.2 | gpt-4o-mini (repo default) |
| Benchmark | SWE-bench Verified, 500 tasks | p. 7, Sec. 3.2 | Our 50-task subset |

Paper's result (Table 1, Sec. 4.1): masking roughly halves cost vs. the raw agent, and solve rate is about the same as LLM-Summary (e.g. Qwen3-Coder 480B: 54.8% for $0.61 vs. 53.4% for $1.29 raw).

## Results

TODO: needs the API key and the real runs.

| Strategy | Resolved / 50 | Avg tokens per task | Avg $ per task |
|---|---|---|---|
| full_history | | | |
| masking | | | |

Does the trend match the paper? If not, why do you think?

## 5 failed runs

| Task | What went wrong | Did it lose something it needed later? |
|---|---|---|
| | | |
