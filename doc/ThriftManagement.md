# Thrift Management

Atbridge thrift is a separate financial-product module. It does not create or alter Savings records and it does not reuse loan balances.

The module registry key is `thrift-management`. Admin routes are under `/admin/thrift`; customer routes are under `/customer/thrift` and `/dashboard/thrift`. All protected routes check the central module state and the seeded `thrift.*` permissions.

Packages are versioned snapshots. Publishing a package makes it available for enrolment; existing accounts retain the package version captured at enrolment.

The additive Alembic revision is `z2a3b4c5d6e7_thrift_management.py`. It creates only thrift tables and is compatible with existing development databases where `create_all` already materialised the tables.
