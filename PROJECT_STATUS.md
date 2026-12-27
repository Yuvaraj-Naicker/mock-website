# Mock website status

## New business orders

Added venture-orders-v1 for projects 002 and 004, an all-scope evidence API and a bank dashboard comparison. The original seed and existing evidence responses remain unchanged. Three temporary-database test cases cover access, business scope, buyer confirmation differences and dashboard availability. No production data or lending decisions.

## Phase 15 evidence preview

The bank dashboard and API expose sample financial schedules and outstanding evidence requests for all five synthetic subjects. See README.md for paths and fixture assumptions. Existing portal responses and SQLite seed data are unchanged.

Verified locally with Python 3.12 and temporary SQLite databases. Two unittest cases covered all five applicants, four terms and access checks. The gateway returned seven healthy portals, five dashboard pages and ten evidence responses. Node checked rendered script syntax. The underwriting desk accepted all 20 sample shapes and reconciled their illustrative annual totals. No live deployment or browser click-through was tested.

Outstanding work includes independently sourced recent transaction confirmations, counterparty relationships, verified venture performance and review of existing flags. No generated schedule should be treated as independent verification. The separate underwriting desk does not automatically import these downloads.
