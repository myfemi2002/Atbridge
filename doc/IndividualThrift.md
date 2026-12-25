# Individual Thrift

An individual plan stores a fixed or permitted custom contribution, frequency, number of periods, maturity date and contribution schedule. Customers can enrol in published packages, accept the terms and record contributions. Staff can create an assisted enrolment by supplying `customer_id` to the admin enrolment endpoint.

Verified contributions are allocated oldest-due-first to the account schedule. Duplicate submissions are controlled by the unique idempotency key. Pending contributions do not increase verified balances until an authorised verifier approves them.
