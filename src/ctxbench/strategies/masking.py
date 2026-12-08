"""A: observation masking.

Papers: SWE-agent (Yang et al. 2024) and The Complexity Trap (Lindenbauer et al. 2025).
Match what The Complexity Trap did. Find out, with page numbers:
  - how many recent observations stay visible
  - what text replaces a hidden one
  - whether only command output gets hidden, or the model's own replies too
"""

from ctxbench.messages import ContextView
from ctxbench.strategies.base import ContextStrategy, body, pinned  # noqa: F401


class ObservationMasking(ContextStrategy):
    name = "masking"

    # The Complexity Trap (arXiv 2508.21433v3):
    #   - window M = 10 turns (p. 6, Sec. 3.2); one observation per turn, so the
    #     last 10 observations stay visible. The repo's default was 5 (SWE-agent's value, p. 18).
    #   - placeholder example: "Previous 8 lines omitted for brevity." (p. 5, Sec. 3.1)
    #   - only observations are masked; reasoning and actions kept in full (p. 5, Sec. 3.1)
    PLACEHOLDER = "Previous {lines} lines omitted for brevity."

    def __init__(self, window=10):
        self.window = window

    def build_view(self, history):
        msgs = [t.as_message() for t in pinned(history)]
        rest = body(history)
        obs_ids = [t.id for t in rest if t.kind == "observation"]
        visible = set(obs_ids[-self.window:]) if self.window > 0 else set()
        hidden = []
        for t in rest:
            if t.kind == "observation" and t.id not in visible:
                lines = len(t.content.splitlines())
                msgs.append(t.as_message(self.PLACEHOLDER.format(lines=lines)))
                hidden.append(t.id)
            else:
                msgs.append(t.as_message())  # actions and recent outputs, in full
        return ContextView(msgs, hidden)
