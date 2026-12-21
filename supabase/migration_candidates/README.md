# Lending migration candidates

These SQL files are retained as local copies of the prepared lending migrations.
Identical copies now exist in `supabase/migrations`. They have not been applied
to the hosted database.
They contain schema definitions and draft pricing reference rows. They contain
no environment values or API credentials.

## Order

1. `20261219000100_pricing_baseline.sql` creates pricing versions and rules.
2. `20261219000200_lending_core.sql` creates the borrower, application, offer,
   loan, repayment, payment, ledger, request and support tables.
3. `20261219000300_application_details.sql` adds the application details column
   used by the lending workflow.
4. `20261221000100_pricing_amount_policies.sql` creates the generalized amount
   policy table.
5. `20261221000200_pricing_amount_engine_baseline.sql` activates the available
   quote engine for KSh 1,000–2,000,000 and copies the exact package fees into
   an approved pricing version.
6. `20261221000300_quote_policy_enforcement.sql` lets generalized quotes point
   to the approved policy and adds a database trigger that rejects mismatched
   fee, interest, term or pricing-basis values.

The version identifiers are unique within the local migration files. The
original proposals remain in `supabase/proposals` for reference.

## Before deployment

- Compare the candidates with the actual target schema and migration history.
  This preparation did not contact the hosted project.
- Obtain review of the schema and data handling before promoting the files.
- Confirm the pricing amounts, fee treatment, repayment allocation, due dates
  and accounting rules with the business. The generalized policy is versioned,
  keeps exact package fees unchanged, and uses the highest published package
  fee rate above KSh 100,000. The application still requires the normal human
  review and offer workflow before a loan can be created.
- Test the migrations in order against a disposable PostgreSQL database and
  run the lending workflow against that database. The syntax check performed
  during preparation does not establish database compatibility or deployment
  readiness.
- The migration files have been copied to the active migrations directory in
  order. Follow the project's deployment process after the remaining
  prerequisites are satisfied. Keep real borrower records out of test data.

No hosted migration or production write is part of this preparation.

## Local execution result

The pricing and lending dependency chain executed successfully in order on a
fresh disposable PostgreSQL 15 cluster. A generalized KSh 1,000,000 quote was
inserted through the database guard with the expected KSh 49,990 fee and
`largest_package_rate` basis.

The test script is `work/test_migration_candidates.py`. It requires the local
PostgreSQL 15 binaries and the Python `pglast` package. It creates and removes
its own temporary cluster. It does not load project environment files or
connect to Supabase.

This test covers the pricing/lending dependency chain on a fresh database. It
does not cover the existing active migration, an existing hosted schema, or
the application server's end-to-end behavior. The generalized pricing
migrations were also executed against a separate disposable PostgreSQL 15
cluster with a real generalized quote insert to verify their SQL, dependency
order and trigger enforcement.

## Hosted compatibility check — 2026-12-19

The read-only check in `work/check_hosted_migration_compatibility.py` connected
to the configured Supabase PostgreSQL endpoint. It reported PostgreSQL 17,
availability of the UUID default function, and no existing relation-name
collisions for the 17 candidate tables and 7 explicitly named indexes.

The `supabase_migrations.schema_migrations` relation was not found through
this connection, so recorded migration versions could not be verified.
The follow-up check confirmed that the `supabase_migrations` schema itself
was absent. Two relations with the same history-table name exist elsewhere,
including one in an auth/storage managed schema. Their contents were not
queried and cannot establish the project's migration history.
This is a name-collision check, not a complete deployment approval. The
existing active migration and any other deployment dependencies still need
to be reconciled with the target environment before promotion.

The check queried database metadata only, used a read-only transaction, and
made no hosted schema or application-data changes. Connection values are
excluded from its output.
