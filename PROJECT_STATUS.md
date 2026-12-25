# Mock website status

## Phase 15 evidence preview

The bank dashboard and API expose sample financial schedules and outstanding evidence requests for all five synthetic subjects. See README.md for paths and fixture assumptions. Existing portal responses and SQLite seed data are unchanged.

Verified locally with Python 3.12 and temporary SQLite databases. Two unittest cases covered all five applicants, four terms and access checks. The gateway returned seven healthy portals, five dashboard pages and ten evidence responses. Node checked rendered script syntax. The underwriting desk accepted all 20 sample shapes and reconciled their illustrative annual totals. No live deployment or browser click-through was tested.

Outstanding work includes independently sourced recent transaction confirmations, counterparty relationships, verified venture performance and review of existing flags. No generated schedule should be treated as independent verification. The separate underwriting desk does not automatically import these downloads.
