import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from bank_portal.app import app
from bank_portal.evidence import PROJECTS
from shared import db


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for change in (
            patch.object(db, "DB_PATH", Path(temp.name) / "test.db"),
            patch.dict(os.environ, PORTAL_AUTH_ENABLED="true"),
        ):
            change.start()
            self.addCleanup(change.stop)
        db.init_db()
        gateway = FastAPI()
        gateway.mount("/bank", app)
        self.client = TestClient(gateway)
        self.addCleanup(self.client.close)
        self.headers = {"X-API-Key": db.create_api_key("test", "all")["api_key"]}

    def test_venture(self):
        for pan, gap, total in [("ZZZPM0002A", 0, 285000), ("ZZZPS0004A", 100000, 535000)]:
            path = f"/bank/api/v1/bank/{pan}/evidence/venture"
            self.assertEqual(self.client.get(path).status_code, 401)
            result = self.client.get(path, headers=self.headers)
            self.assertEqual(result.status_code, 200)
            row = result.json()
            self.assertEqual(row["monthly_sales_inr"], total)
            self.assertEqual(row["confirmed_inr"], total - gap)
            self.assertEqual(row["disputed_orders"], ["PO-04-B"] if gap else [])
            self.assertEqual(bool(row["linked_history"]["flagged_ids"]), bool(gap))
            self.assertEqual(row["project_cost_inr"], row["requested_inr"] + row["own_contribution_inr"])
            self.assertEqual(self.client.get(path+"?months=24",headers=self.headers).status_code,422)
        self.assertEqual(self.client.get("/bank/api/v1/bank/ZZZPY0001A/evidence/venture",headers=self.headers).status_code,404)

    def test_access(self):
        url = "/bank/api/v1/bank/ZZZPY0001A/evidence/supplement"
        self.assertEqual(self.client.get(url).status_code, 401)
        bank = {"X-API-Key": db.create_api_key("limited", "bank")["api_key"]}
        self.assertEqual(self.client.get(url, headers=bank).status_code, 403)
        self.assertEqual(
            self.client.get(url + "?months=25", headers=self.headers).status_code, 422
        )
        self.assertEqual(
            self.client.get(
                url.replace("ZZZPY0001A", "unknown"), headers=self.headers
            ).status_code,
            404,
        )
        with patch.dict(os.environ, PORTAL_AUTH_ENABLED="false"):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_five_cases(self):
        for pan, p in PROJECTS.items():
            url = f"/bank/api/v1/bank/{pan}"
            original = self.client.get(url, headers=self.headers).json()
            page = self.client.get("/bank/", params={"pan": pan})
            self.assertIn("Review gaps", page.text)
            self.assertEqual("View new business dataset" in page.text, pan in ("ZZZPM0002A", "ZZZPS0004A"))
            review = self.client.get(
                url + "/evidence/review", headers=self.headers
            ).json()
            self.assertEqual(len(review["flagged_ids"]), [5, 0, 0, 9, 16][p.number - 1])
            self.assertEqual(review["facility_conflict"], p.number in (3, 4, 5))
            self.assertEqual(len(review["excluded_ids"]), 2)
            self.assertEqual(
                len(review["filing_exceptions"]), [0, 0, 1, 2, 4][p.number - 1]
            )
            if p.number == 5:
                self.assertEqual(review["unverified_documents"], ["GSTREG"])
                self.assertEqual(len(review["unscheduled_facilities"]), 1)
            for term in (24, 36, 48, 60):
                res = self.client.get(
                    url + "/evidence/supplement",
                    params={"months": term},
                    headers=self.headers,
                )
                self.assertEqual(res.status_code, 200)
                self.assertEqual(res.headers["cache-control"], "no-store")
                self.assertLess(len(res.content), 512 * 1024)
                data = res.json()
                self.assertEqual(data["project_id"], review["project_id"])
                self.assertEqual(data["ref"], f"SYN-R-{p.number:03}")
                self.assertEqual(len(data["forecast"]), term)
                self.assertEqual(data["forecast"][0]["month"], "2027-01")
                self.assertEqual(len(data["annual"]["months"]), 12)
                annual = data["annual"]
                self.assertEqual(
                    sum(int(m["net"]) for m in annual["months"]),
                    int(annual["closing"]) - int(annual["opening"]),
                )
                self.assertEqual(
                    {e["transaction_id"] for e in data["edges"]},
                    {r["transaction_id"] for r in annual["rows"]},
                )
                for a in db.fetch_record("cibil", pan)["accounts"]:
                    if a["account_type"] in review["unscheduled_facilities"]:
                        continue
                    rows = [
                        r
                        for r in data["repayments"]
                        if r["facility"] == a["account_type"]
                    ]
                    self.assertEqual(
                        sum(Decimal(r["principal"]) for r in rows), a["balance_inr"]
                    )
                    self.assertTrue(
                        all(
                            Decimal(r["principal"]) + Decimal(r["interest"])
                            <= a["emi_inr"]
                            for r in rows
                        )
                    )
            self.assertEqual(
                self.client.get(url, headers=self.headers).json(), original
            )
