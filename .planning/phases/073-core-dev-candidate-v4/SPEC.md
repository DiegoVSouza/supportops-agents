# 073 - p01-dev-v4: complete the v3 measurement

Owner reply 2026-12-22 to "prepare p01-dev-v4?": "faz". Offline only; the live run needs its own go.

`p01-dev-v3` stopped after 8 of 18 on the rolling token limit. v4 runs the unchanged v3 prompt on the same 18 cases, at most 72 calls, admitted only by lab phase 079. Adds `scripts/harness/token_window.py` (lab) so the 24-hour token window is checked before a run. Dataset, graders, thresholds, caps and holdout unchanged.
