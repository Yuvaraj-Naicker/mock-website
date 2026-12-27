# MSME Mock Portals v5 (All 7 Portals — Team Error 404 Dataset + Built-In API Key Manager)

Seven standalone local FastAPI mock portals backed by one shared SQLite database (`shared/mock_portals.db`), pre-seeded with the **5 Team Error 404 applicants**:
`Yuvaraj`, `Mohanapriya`, `Sowmiya`, `Sathiya`, and `Nithya` (`ZZZPY0001A`–`ZZZPN0005A`), including all **359 bank statement transactions**.

## Portals & Local URLs

| Portal | URL | Key JSON Endpoints (`X-API-Key` required) |
| :--- | :--- | :--- |
| **Udyam Registration Portal (Mock)** | `http://127.0.0.1:8101` | `GET /api/v1/udyam`, `GET /api/v1/udyam/{pan_or_udyam}` |
| **JanSamarth Portal (Mock)** | `http://127.0.0.1:8102` | `GET /api/v1/schemes/{pan}`, `POST /api/v1/schemes/evaluate` |
| **DigiLocker (Mock)** | `http://127.0.0.1:8103` | `GET /api/v1/docs/{pan}`, `GET /api/v1/docs/{pan}/{doc_type}` (`PANCR`, `ADHAR`, `UDYAM`, `GSTREG`, `BANKSTMT`), `POST /api/v1/oauth/consent` |
| **GST Portal (Mock)** | `http://127.0.0.1:8104` | `GET /api/v1/gst/{pan_or_gstin}` |
| **Income Tax e-Filing Portal (Mock)** | `http://127.0.0.1:8105` | `GET /api/v1/itr/{pan}` |
| **TransUnion CIBIL (Mock)** | `http://127.0.0.1:8106` | `GET /api/v1/cibil/{pan}` |
| **Demo Bank of India — Statement Viewer (Mock)** | `http://127.0.0.1:8107` | `GET /api/v1/bank`, `/api/v1/bank/{pan_or_acct}`, `/summary`, `/transactions`, `/anomalies`, `/statement.csv` |

* **Health check on every portal (public):** `GET /api/v1/health`
* **Interactive Swagger docs on every portal:** `/docs`
* **Built-in API Keys tab:** Create scoped (`udyam`, `jansamarth`, `digilocker`, `gst`, `itr`, `cibil`, `bank`) or `all`-portal `X-API-Key` tokens directly inside any website, copy once, test in the **API Playground** tab, or revoke anytime.
* **Pre-seeded starter key (`scope=all`):** `err404_dev_2026`

## Quick Start

```powershell
Expand-Archive msme_mock_portals_v5.zip -DestinationPath . -Force
cd msme_mock_portals
pip install -r requirements.txt
python run_portals.py
```

Or run via Docker Compose:

```powershell
docker compose up --build
```

To serve all portals from one FastAPI process under a shared gateway:

```powershell
python -m uvicorn gateway:root --host 127.0.0.1 --port 8000
```

The portal dashboards are available under `/udyam`, `/jansamarth`, `/digilocker`, `/gst`, `/itr`, `/cibil`, and `/bank`.

For Render, create a **Web Service** using the Dockerfile. Its default container command runs the gateway on Render's `$PORT`; open `/bank` to view the Demo Bank dashboard.

## Underwriting evidence preview

Open the bank dashboard, select a synthetic applicant and enter an active all-portal key in **Underwriting evidence**. Use **Review gaps** to inspect dated exceptions, mismatched facilities, identity holds and pending confirmations. Choose 24, 36, 48 or 60 months and select **Download sample JSON**. The default is 36 months. This combined view needs the all-portal scope even when the other endpoints run without authentication.

| Gateway GET path | Result |
|---|---|
| `/bank/api/v1/bank/{pan}/evidence/review` | Bank, bureau, GST and DigiLocker observations with unresolved requests |
| `/bank/api/v1/bank/{pan}/evidence/supplement?months=36` | Synthetic supplement-1 attachment for the selected project |

Omit the first `/bank` when using the standalone bank service. Use the same X-API-Key header as the other endpoints. Only the five seeded PANs are supported.

### Interpretation

These examples use a 22 December 2026 cutoff and an illustrative validity date of 31 January 2027. Projects 002 and 004 use the new venture route. Their linked enterprise history is separate from the new budgets. The remaining projects use the existing business route. The annual ledger is an illustrative monthly allocation of fixed FY 2025–26 totals. Its simulated entries and related edges come from the same fixture. Forecasts are flat budget assumptions. Amortization assumes 1% monthly interest with half-even rounding to paise. Unsupported revolving or non-amortizing balances stay unresolved.

**Do not pin these samples as independent evidence.** The examples do not establish actual payments, income, ownership, orders, or independent counterparty relationships. The review view lists recent movements requiring separate confirmation. No recent transfers are automatically certified. The desk still needs reviewed source documents and its existing issuer-controlled import. Nothing here changes application status, approves a loan, or edits the original seed.

Run `python -m unittest -v test_evidence` from the repository root after installing the existing requirements. Tests use a temporary SQLite database.

## Synthetic new business orders

Choose Mohanapriya or Sathiya in the bank dashboard, enter the all-portal demo key and select **View new business dataset**. The authenticated gateway route is `GET /bank/api/v1/bank/{pan}/evidence/venture`. The sample term is fixed at 36 months.

| Project | Test label | Monthly order claims | Buyer confirmations | Difference |
|---|---|---:|---:|---:|
| Pilot Works 2 | Clean | ₹2,85,000 | ₹2,85,000 | ₹0 |
| Pilot Works 4 | Simulated order inflation | ₹5,35,000 | ₹4,35,000 | ₹1,00,000 |

Compare PO-04-B with CONF-04-B. The synthetic buyer confirms ₹1 lakh against a ₹2 lakh declaration. These labels apply only to fictional purchase orders. Prior bank activity stays separate. These are editable test inputs for the desk, independent of the historical supplement preview. Never use the sample as verified evidence or a decision.
