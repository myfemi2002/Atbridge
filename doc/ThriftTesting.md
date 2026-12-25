# Thrift Testing

Focused coverage is in `backend/tests/test_thrift.py` and verifies:

- package creation and publishing;
- customer enrolment and schedule creation;
- idempotent contribution recording;
- contribution verification and verified-balance updates;
- rotational group capacity and repeatable locked allocation.

Executed locally on 2026-12-24:

- `py -m pytest -q tests/test_thrift.py` — 2 passed;
- `py -m compileall -q backend/app backend/migrations/versions` — passed;
- `py -m alembic upgrade head` — reached `z2a3b4c5d6e7` on SQLite;
- frontend `npm.cmd run lint` and `npm.cmd run build` — passed.

PostgreSQL and browser acceptance remain to be run in an environment with the approved database and browser fixtures.
