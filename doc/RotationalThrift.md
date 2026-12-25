# Rotational Thrift

Rotational packages require a participant capacity. Enrolment places members into an open group; a group is full before allocation is allowed. Allocation is performed on the server with `secrets.SystemRandom().shuffle`, assigns unique payout positions and creates a persisted rotation schedule.

Allocation is idempotent and sets `allocation_locked` once generated. A second allocation request returns the existing schedule and cannot reshuffle members.
