# Agent Collection Management

Collection agents reuse the existing staff authentication and RBAC system. An agent is a user with the `collection_agent` role and is not given a separate login system.

Administrators can register an agent, assign an active loan, record the collection area and expected amount, and review confirmed collections. A loan cannot have more than one active assignment through the assignment endpoint.

Customer repayments and agent remittances are separate events:

- A customer repayment is posted through the existing repayment service and affects the customer loan balance only after verification.
- An agent remittance records funds received from the agent and does not reduce the customer's loan a second time.

Use `/admin/repayments/agents` and `/admin/repayments/agent-remittances` for the current operational workflow.
