# Remote database audit

## Scope and outcome

The linked Hustler project (ufehwksvcqvuckegxstw) was inspected on 18 December 2026 using native PostgreSQL 17 tools. No Docker services were used. No migrations were applied and no borrower or financial records were modified.

The remote database contains managed schemas and has no tables in the public schema in the catalog snapshot. This finding covers the inspected connection and snapshot. It does not establish that the entire database is empty.

## Backup and inventory

- Schema-only backup: [hustler_remote_schema_20261218T164237Z.sql](../backups/hustler_remote_schema_20261218T164237Z.sql)
- Detailed catalog inventory: [JSON](../backups/hustler_remote_inventory_20261218T164433Z.json)
- Readable object inventory: [Markdown](../backups/hustler_remote_inventory_20261218T164433Z_report.md)

The schema backup was produced by pg_dump 17.12 with schema-only output. The command completed successfully. A restore was not tested. The backup excludes table data and cannot recover borrower or financial records. Keep the backup and inventory private.

## Existing objects

| Object | Count |
| --- | ---: |
| Tables | 41 |
| Columns | 396 |
| Indexes | 147 |
| Constraints | 142 |
| Routine signatures | 111 |
| Non-internal triggers | 12 |
| Public tables | 0 |

Table distribution was 27 in auth, 3 in realtime, 10 in storage and 1 in vault. The detailed inventory lists columns, indexes, constraints including foreign keys, routine signatures and trigger names. Routine bodies and trigger behavior were not evaluated.

Row-level security policies were not assessed. This report cannot establish the suitability of existing policies or authorize production use.

## Migration history and local files

The requested remote migration listing returned an empty migrations list. The CLI skipped the local .gitkeep file because it is not a migration. The local supabase/migrations directory contains no SQL migrations. The local seed file is a placeholder.

## Comparison with application requirements

The application design in [database.md](database.md) calls for account and borrower records, products and pricing, applications and events, quotes and offers, agreements and loans, repayment schedules, payment records, disbursements, ledger entries, notifications, support, processing jobs and request records. No corresponding public tables were present in the snapshot.

The Python pricing module currently holds the eight supplied packages in code. It does not read a database table. The proposed pricing increment creates reference tables only. It does not implement the rest of the lending workflow.

## Integrity risks and decisions

- Confirm product mapping before linking package pricing to products.
- Confirm fee treatment and refund rules before approving a pricing version.
- The supplied 12-month term remains subject to the actual loan agreement.
- Financial records need consistent minor-unit amounts, unique provider references, balanced postings and transactional updates.
- Existing managed schemas have their own objects and must remain outside application migration changes.
- No application data was inspected, so existing borrower or financial record counts and reconciliation status remain unknown.

## Proposed increment

[Pricing baseline draft](../supabase/proposals/202612180001_pricing_baseline.sql) creates two new reference tables and inserts the eight supplied packages under a draft version. A catalog check found no relation or type with the proposed table names in public at inspection time. The SQL has not been executed.

The proposal leaves fee treatment unset and does not invent product mappings. It has not been validated on a disposable database. It does not include the remaining application tables or policy configuration. Review the complete schema design and outstanding policy work before any deployment.

## Approval boundary

The proposal is outside the migrations directory. Nothing has been applied. A fresh catalog comparison and a reviewed deployment plan are needed before any future execution.
