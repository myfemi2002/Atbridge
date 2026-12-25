# Random Allocation Controls

Random payout order must not be generated in a browser. Atbridge allocates a full group inside the protected admin endpoint, after loading the group and members under a database lock. The server shuffle assigns each member one unique position and persists the result before the group is marked allocated.

The endpoint refuses incomplete groups and refuses changes after `allocation_locked` is true. The allocation action is recorded in the audit event stream.
