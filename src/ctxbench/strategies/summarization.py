"""B: LLM summarization (the OpenHands condenser).

Papers: OpenHands (Wang et al., ICLR 2025) and The Complexity Trap (Lindenbauer et al. 2025).
We match The Complexity Trap's setup, which is their `summarize_every_n_turns` history
processor (github.com/JetBrains-Research/the-complexity-trap, config
`default_no_demo_checkpoint_same_model_openhands_N=21_M=10.yaml`):

  - A turn is one (action, observation) pair. The system prompt and task are never summarized.
  - When the turns since the last summary reach N + M (21 + 10 = 31), the oldest N of them
    are summarized and the last M stay as they are. So summaries happen at steps 31, 52, 73, ...
  - The summary call gets SUMMARY_PROMPT as its system message. Its user message is the
    problem statement (first summary) or the previous summary (later ones), then the
    turns in <TURN-i> blocks. So the old summary is folded into the next one.
  - "Static checkpointing": the model only ever sees the latest summary, not all of them.
  - Summary calls run at temperature 0 (our LLM always uses 0).
"""

from itertools import groupby

from ctxbench.messages import ContextView
from ctxbench.strategies.base import ContextStrategy, body, pinned

# Copied word for word from the paper's config (summary_system_template). Paper: Figure 11, Appendix E.
SUMMARY_PROMPT = """You are maintaining a context-aware state summary for an interactive agent. You will be given a list of events corresponding to actions taken by the agent, and the most recent previous summary if one exists. Track:

USER_CONTEXT: (Preserve essential user requirements, goals, and clarifications in concise form)

COMPLETED: (Tasks completed so far, with brief results)
PENDING: (Tasks that still need to be done)
CURRENT_STATE: (Current variables, data structures, or relevant state)

For code-specific tasks, also include:
CODE_STATE: (File paths, function signatures, data structures)
TESTS: (Failing cases, error messages, outputs)
CHANGES: (Code edits, variable updates)
DEPS: (Dependencies, imports, external calls)
VERSION_CONTROL_STATUS: (Repository state, current branch, PR status, commit history)

PRIORITIZE:
1. Adapt tracking format to match the actual task type
2. Capture key user requirements and goals
3. Distinguish between completed and pending tasks
4. Keep all sections concise and relevant

SKIP: Tracking irrelevant details for the current task type

Example formats:

For code tasks:
USER_CONTEXT: Fix FITS card float representation issue
COMPLETED: Modified mod_float() in card.py, all tests passing
PENDING: Create PR, update documentation
CODE_STATE: mod_float() in card.py updated
TESTS: test_format() passed
CHANGES: str(val) replaces f"{val:.16G}"
DEPS: None modified
VERSION_CONTROL_STATUS: Branch: fix-float-precision, Latest commit: a1b2c3d"""

CALL_TO_ACTION = ("Now summarize the above turns, following the instructions from the beginning of the prompt. "
                  "You are hard-working and must always perform this task without exceptions.")


def turns_of(history):
    """Group the body of the history into turns: all the Turns from one step."""
    return [list(g) for _, g in groupby(body(history), key=lambda t: t.step)]


class LLMSummarization(ContextStrategy):
    name = "summarization"

    def __init__(self, llm, n=21, keep_last=10):
        self.llm = llm
        self.n = n  # turns summarized at once (paper: N = 21)
        self.keep_last = keep_last  # recent turns always kept as-is (paper: M = 10)
        self.summary = None  # the latest checkpoint message, or None before the first summary
        self.summarized = 0  # how many turns the summary covers

    def build_view(self, history):
        turns = turns_of(history)
        if self.summarized > len(turns):  # a new, shorter history: start over
            self.summary, self.summarized = None, 0

        extra_tokens, extra_cost = 0, 0.0
        # The paper's code summarizes once per step; history grows by one turn per step,
        # so this loop also runs at most once per step. It only matters if we're handed a long history.
        while len(turns) - self.summarized >= self.n + self.keep_last:
            chunk = turns[self.summarized : self.summarized + self.n]
            reply = self.llm.complete(self.summary_messages(history, chunk))
            self.summary = f"Checkpoint for the last {len(chunk)} turns:\n{reply.text}"
            self.summarized += len(chunk)
            extra_tokens += reply.tokens
            extra_cost += reply.cost

        messages = [t.as_message() for t in pinned(history)]
        if self.summary is not None:
            messages.append({"role": "assistant", "content": self.summary})  # the paper's code uses assistant
        hidden = [t.id for turn in turns[: self.summarized] for t in turn if t.kind == "observation"]
        messages += [t.as_message() for turn in turns[self.summarized :] for t in turn]
        return ContextView(messages, hidden, extra_tokens, extra_cost)

    def summary_messages(self, history, chunk):
        """The two messages sent to the summarizer, built the same way as the paper's code."""
        if self.summary is None:
            task = next(t.content for t in history if t.kind == "task")
            prompt = f"<PROBLEM_STATEMENT>\n{task}\n</PROBLEM_STATEMENT>\n"
        else:
            prompt = f"<PREVIOUS_CHECKPOINT>\n{self.summary}\n</PREVIOUS_CHECKPOINT>\n"
        for i, turn in enumerate(chunk):
            prompt += f"\n<TURN-{i}>\n"
            for t in turn:
                prompt += f"{t.role.upper()}: {t.content}\n"
            prompt += f"\n</TURN-{i}>\n"
        prompt += CALL_TO_ACTION
        return [{"role": "system", "content": SUMMARY_PROMPT}, {"role": "user", "content": prompt}]
