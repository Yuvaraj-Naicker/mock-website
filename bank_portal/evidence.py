"""Versioned synthetic fixtures. No customer input or decision logic."""

from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict

from shared.auth import make_auth_dependency
from shared.db import fetch_meta, fetch_record

CUTOFF = "2026-12-22"
D = Decimal


class Project(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")
    number: int
    business: str
    equipment: str
    # Fixed synthetic FY ledger assumptions, independent of submitted declarations.
    sales: int
    costs: int
    taxes: int
    emi: int
    issuer_balances: tuple[int, ...]
    forecast_collections: int
    forecast_costs: int
    venture_income: int | None = None


PROJECTS = {
    "ZZZPY0001A": Project(
        number=1,
        business="Yuvaraj Agro Traders",
        equipment="Grain sorter",
        sales=310000000,
        costs=282770000,
        taxes=5924188,
        emi=41200,
        issuer_balances=(1650000,),
        forecast_collections=25800000,
        forecast_costs=23600000,
    ),
    "ZZZPM0002A": Project(
        number=2,
        business="Mohanapriya Textiles",
        equipment="Power loom",
        sales=48000000,
        costs=44164000,
        taxes=725109,
        emi=16500,
        issuer_balances=(610000,),
        forecast_collections=265000,
        forecast_costs=160000,
        venture_income=42000,
    ),
    "ZZZPS0003A": Project(
        number=3,
        business="Sowmiya Foods",
        equipment="Packaging line",
        sales=72000000,
        costs=65310000,
        taxes=1427288,
        emi=40100,
        issuer_balances=(770000, 400000),
        forecast_collections=6000000,
        forecast_costs=5460000,
    ),
    "ZZZPS0004A": Project(
        number=4,
        business="Sathiya Electricals",
        equipment="Winding machine",
        sales=480000000,
        costs=436040000,
        taxes=10692612,
        emi=63700,
        issuer_balances=(1200000, 820000),
        forecast_collections=435000,
        forecast_costs=320000,
        venture_income=55000,
    ),
    "ZZZPN0005A": Project(
        number=5,
        business="Nithya Stationers",
        equipment="Binding press",
        sales=21000000,
        costs=20368000,
        taxes=64722,
        emi=17300,
        issuer_balances=(200000, 136000, 100000),
        forecast_collections=1750000,
        forecast_costs=1700000,
    ),
}


def month(start: date, offset: int) -> str:
    year, index = divmod(start.month - 1 + offset, 12)
    return f"{start.year + year:04}-{index + 1:02}"


def share(total: int, index: int) -> int:
    base, extra = divmod(total, 12)
    return base + int(index < extra)


def history(p: Project, ref: str):
    rows, months, edges = [], [], []
    opening = 500000 * p.number
    closing = opening
    for i in range(12):
        period = month(date(2025, 4, 1), i)
        credits = share(p.sales, i)
        debits = 0
        for day, party, amount, kind in (
            (4, "Kumar & Co", credits, "sale"),
            (10, "Regular Supplier Pvt Ltd", -share(p.costs, i), "expense"),
            (15, "Tax office", -share(p.taxes, i), "income_tax"),
            (
                20,
                "Maintenance vendor",
                -share(20000 * p.number, i),
                "maintenance_capex",
            ),
            (25, "Demo Bank of India", -p.emi, "debt_repayment"),
        ):
            posted = f"{period}-{day:02}"
            tid = f"{ref}-FY-{posted}"
            rows.append(
                {
                    "transaction_id": tid,
                    "posted": posted,
                    "party": party,
                    "signed_inr": str(amount),
                }
            )
            sender, recipient = (party, ref) if amount > 0 else (ref, party)
            edges.append(
                {
                    "document": "SIM-" + tid,
                    "transaction_id": tid,
                    "posted": posted,
                    "sender": sender,
                    "recipient": recipient,
                    "amount": str(abs(amount)),
                    "kind": kind,
                }
            )
            debits += max(0, -amount)
        closing += credits - debits
        months.append(
            {
                "month": period,
                "credits": str(credits),
                "debits": str(debits),
                "net": str(credits - debits),
            }
        )
    annual = {
        "document": f"SIM-{ref}-FY26",
        "start": "2025-04-01",
        "end": "2026-03-31",
        "opening": str(opening),
        "closing": str(closing),
        "opening_receivables": "0",
        "closing_receivables": "0",
        "rows": rows,
        "months": months,
    }
    return annual, edges


def repayments(accounts):
    # Synthetic 1% monthly model. No schedule for revolving or non-amortizing facilities.
    rows, gaps = [], []
    for a in accounts:
        if a["status"] != "Open":
            continue
        name = a["account_type"]
        balance, emi = D(str(a["balance_inr"])), D(str(a["emi_inr"]))
        payments = []
        for i in range(1, 121):
            interest = (balance / 100).quantize(D("0.01"), rounding=ROUND_HALF_EVEN)
            if balance <= 0 or emi <= interest or "credit card" in name.lower():
                break
            principal = min(balance, emi - interest)
            payments.append(
                {
                    "facility": name,
                    "due": month(date.fromisoformat(CUTOFF), i) + "-25",
                    "principal": str(principal),
                    "interest": str(interest),
                }
            )
            balance -= principal
        if balance or not payments:
            gaps.append(name)
        else:
            rows.extend(payments)
    return rows, gaps


def package(p: Project, accounts, term: int):
    n = p.number
    ref = f"SYN-R-{n:03}"
    route = "new" if p.venture_income is not None else "existing"
    project = f"{ref}-{route}-01"
    annual, edges = history(p, ref)
    payments, gaps = repayments(accounts)
    funding = {
        "quotation_id": "SIM-QUOTE-" + project,
        "source_document": "SIM-FUNDS-" + project,
        "purpose": "Purchase and install " + p.equipment,
        "supplier": f"Demo Machinery {n}",
        "equipment": p.equipment,
        "quote": str(900000 * n),
        "installation": str(100000 * n),
        "deposit_reference": "Escrow-" + project,
        "owner_funds": str(200000 * n),
        "deposited": "2026-12-10",
    }
    forecast = []
    for i in range(term):
        period = month(date.fromisoformat(CUTOFF), i + 1)
        # Proposed venture budgets are separate from the linked enterprise ledger.
        tax = 12000 * n if route == "new" else share(p.taxes, i % 12)
        forecast.append(
            {
                "month": period,
                "document": f"SIM-BUDGET-{project}-{period}",
                "operating_receipts": str(p.forecast_collections),
                "expenses": str(p.forecast_costs),
                "taxes": str(tax),
                "investment": str(2500 * n),
                "working_capital_increase": str(5000 * n),
            }
        )
    return {
        "service": "supplement",
        "version": "supplement-1",
        "synthetic": True,
        "ref": ref,
        "project_id": project,
        "beneficiary": f"Pilot Works {n}" if route == "new" else p.business,
        "as_of": CUTOFF,
        "valid_until": "2027-01-31",
        "annual": annual,
        "network_document": "SIM-FY-ONLY-" + ref,
        "edges": edges,
        "funding": funding,
        "debt_document": "SIM-SCHEDULE-" + ref,
        "repayments": payments,
        "forecast": forecast,
    }, gaps


def review(p, data, gaps, bank, bureau, gst, locker):
    recent = [t for t in bank["transactions"] if t["date"] <= CUTOFF]
    balances = [a["balance_inr"] for a in bureau["accounts"] if a["status"] == "Open"]
    return {
        "synthetic": True,
        "project_id": data["project_id"],
        "as_of": CUTOFF,
        "notice": "Illustrations only. Independent records and human review required.",
        "funding": data["funding"],
        "venture": None
        if p.venture_income is None
        else {
            "beneficiary": data["beneficiary"],
            "linked_business": p.business,
            "illustrative_monthly_income_inr": p.venture_income,
            "monthly_sales_budget_inr": p.forecast_collections,
            "monthly_cost_budget_inr": p.forecast_costs,
            "required": [
                "Independent income proof",
                "Venture orders and performance records",
            ],
        },
        "unverified_documents": [
            d["doc_type"] for d in locker["documents"] if not d["verified"]
        ],
        "gst_status": gst["status"],
        "filing_exceptions": [
            f
            for f in gst["filings"]
            if f["gstr1_status"] != "Filed" or f["gstr3b_status"] != "Filed"
        ],
        "max_dpd": bureau["max_dpd"],
        "settlements": bureau["settlements"],
        "write_offs": bureau["write_offs"],
        "issuer_balances_inr": p.issuer_balances,
        "bureau_balances_inr": balances,
        "facility_conflict": sorted(balances) != sorted(p.issuer_balances),
        "unscheduled_facilities": gaps,
        "flagged_ids": [t["txn_id"] for t in recent if t["anomaly"]],
        "zero_event_ids": [
            t["txn_id"] for t in recent if not t["credit_inr"] and not t["debit_inr"]
        ],
        "excluded_ids": [
            t["txn_id"] for t in bank["transactions"] if t["date"] > CUTOFF
        ],
        "confirmation_requests": [
            {
                "transaction_id": t["txn_id"],
                "posted": t["date"],
                "party": t["counterparty"],
                "credit_inr": t["credit_inr"],
                "debit_inr": t["debit_inr"],
            }
            for t in recent
            if t["credit_inr"] or t["debit_inr"]
        ],
        "network_required": "Independent recent confirmations and counterparty-to-counterparty links",
    }


class Order(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid")
    reference: str
    buyer: str
    declared_inr: int
    confirmed_inr: int
    confirmation_id: str


# Fictional monthly purchase orders, separate from prior enterprise receipts.
ORDERS = {
    2: (
        Order(reference="PO-02-A", buyer="Sample Weavers", declared_inr=165000,
              confirmed_inr=165000, confirmation_id="CONF-02-A"),
        Order(reference="PO-02-B", buyer="Sample Fabrics", declared_inr=120000,
              confirmed_inr=120000, confirmation_id="CONF-02-B"),
    ),
    4: (
        Order(reference="PO-04-A", buyer="Sample Motors", declared_inr=335000,
              confirmed_inr=335000, confirmation_id="CONF-04-A"),
        Order(reference="PO-04-B", buyer="Sample Drives", declared_inr=200000,
              confirmed_inr=100000, confirmation_id="CONF-04-B"),
    ),
}


def venture_sample(project: Project, observations: dict) -> dict:
    n = project.number
    if n not in ORDERS:
        raise HTTPException(404, "Select a new business project.")
    orders = ORDERS[n]
    declared = sum(o.declared_inr for o in orders)
    confirmed = sum(o.confirmed_inr for o in orders)
    return {
        "synthetic": True,
        "dataset": "venture-orders-v1",
        "ref": f"SYN-R-{n:03d}",
        "business": f"Pilot Works {n}",
        "scenario": "clean" if n == 2 else "simulated_order_inflation",
        "as_of": CUTOFF,
        "equipment": project.equipment,
        "term_months": 36,
        "project_cost_inr": 1000000 * n,
        "own_contribution_inr": 200000 * n,
        "requested_inr": 800000 * n,
        "monthly_sales_inr": declared,
        "monthly_expenses_inr": project.forecast_costs,
        "monthly_orders": [o.model_dump() for o in orders],
        "confirmed_inr": confirmed,
        "unconfirmed_inr": declared - confirmed,
        "disputed_orders": [o.reference for o in orders if o.declared_inr != o.confirmed_inr],
        "linked_history": {k: observations[k] for k in
                           ("flagged_ids", "facility_conflict", "max_dpd", "settlements")},
    }


def get_evidence(
    identifier: str,
    view: Literal["review", "supplement", "venture"],
    response: Response,
    key: Annotated[dict, Depends(make_auth_dependency("bank"))],
    months: int = 36,
):
    if key["scope"] != "all" or key["key_id"] == "AUTH-DISABLED":
        raise HTTPException(403, "Combined records require an active all-portal key.")
    if months not in (24, 36, 48, 60):
        raise HTTPException(422, "Choose 24, 36, 48 or 60 months.")
    pan = identifier.upper()
    project = PROJECTS.get(pan)
    if not project:
        raise HTTPException(404, "Unknown synthetic project")
    records = [fetch_record(k, pan) for k in ("bank", "cibil", "gst", "digilocker")]
    if (
        any(not r or r["pan"] != pan for r in records)
        or fetch_meta("bank").get("as_of_date") != CUTOFF
        or records[0]["business"] != project.business
    ):
        raise HTTPException(409, "Source scope or cutoff mismatch")
    data, gaps = package(project, records[1]["accounts"], months)
    response.headers["Cache-Control"] = "no-store"
    if view == "venture":
        if months != 36:
            raise HTTPException(422, "The venture dataset covers 36 months.")
        return venture_sample(project, review(project, data, gaps, *records))
    if view == "review":
        return review(project, data, gaps, *records)
    response.headers["Content-Disposition"] = (
        f'attachment; filename="{data["project_id"]}.json"'
    )
    return data
