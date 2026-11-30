# Week 4 baseline (qwen3:4b, one run per scenario, no failures injected)

Result: 9 of 10 scenarios passed (S1, S2, S4-S10). S3 failed.

S3 (cancel order 101): the model wrote the cancel_order call as plain text
in its reply instead of making a real tool call. The loop saw no tool call
and stopped, so the order stayed placed. Failure type: model error
(described the action instead of doing it).

Caveats: one run each, so this is not a reliability number yet. The
reply_contains checks (S1, S2) are not implemented yet.