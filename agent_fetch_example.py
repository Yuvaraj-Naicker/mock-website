"""Sample async fetcher for Agent 1 (pulls all 7 mock portals using X-API-Key)."""
import asyncio
import os
import httpx

API_KEY = os.getenv("PORTAL_API_KEY", "err404_dev_2026")

async def fetch_applicant_bundle(pan: str, gstin: str) -> dict:
    headers = {"X-API-Key": API_KEY}
    urls = {
        "udyam":          f"{os.getenv('UDYAM_BASE_URL', 'http://127.0.0.1:8101')}/api/v1/udyam/{pan}",
        "jansamarth":     f"{os.getenv('JANSAMARTH_BASE_URL', 'http://127.0.0.1:8102')}/api/v1/schemes/{pan}",
        "digilocker":     f"{os.getenv('DIGILOCKER_BASE_URL', 'http://127.0.0.1:8103')}/api/v1/docs/{pan}",
        "aadhaar":        f"{os.getenv('DIGILOCKER_BASE_URL', 'http://127.0.0.1:8103')}/api/v1/docs/{pan}/ADHAR",
        "pan_card":       f"{os.getenv('DIGILOCKER_BASE_URL', 'http://127.0.0.1:8103')}/api/v1/docs/{pan}/PANCR",
        "gst":            f"{os.getenv('GST_BASE_URL', 'http://127.0.0.1:8104')}/api/v1/gst/{gstin}",
        "itr":            f"{os.getenv('ITR_BASE_URL', 'http://127.0.0.1:8105')}/api/v1/itr/{pan}",
        "cibil":          f"{os.getenv('CIBIL_BASE_URL', 'http://127.0.0.1:8106')}/api/v1/cibil/{pan}",
        "bank_summary":   f"{os.getenv('BANK_BASE_URL', 'http://127.0.0.1:8107')}/api/v1/bank/{pan}/summary",
        "bank_anomalies": f"{os.getenv('BANK_BASE_URL', 'http://127.0.0.1:8107')}/api/v1/bank/{pan}/anomalies",
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        out = {}
        for k, u in urls.items():
            r = await client.get(u, headers=headers)
            r.raise_for_status()
            out[k] = r.json()
        return out

if __name__ == "__main__":
    data = asyncio.run(fetch_applicant_bundle("ZZZPY0001A", "33ZZZPY0001A1ZW"))
    print("Fetched endpoints:", list(data.keys()))
    print("DigiLocker Aadhaar:", data["aadhaar"]["document"]["number"])
    print("DigiLocker PAN:", data["pan_card"]["document"]["number"])
    print("CIBIL Score:", data["cibil"]["record"]["score"], data["cibil"]["record"]["derived_cmr"]["cmr_rank"])
    print("Bank Closing Balance:", data["bank_summary"]["record"]["closing_balance_inr"])
    print("Bank Anomalies:", data["bank_anomalies"]["anomalies_count"])
