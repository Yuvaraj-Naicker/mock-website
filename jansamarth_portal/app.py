import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

sys.path.append(str(Path(__file__).resolve().parents[1]))
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_applicants, fetch_record
from shared.ui import env, render_shell

PORTAL_ID = "jansamarth"
app = FastAPI(title="JanSamarth Portal (Mock)", version="4.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

BODY = env.from_string("""
<div class="card">
  <h2 style="margin:0">{{ rec.business }}</h2>
  <div style="font-size:13px;color:#475569;margin-top:4px">Applicant: {{ rec.name }} &middot; PAN: <code>{{ rec.pan }}</code> &middot; GST Status: <strong>{{ gst.status }}</strong> &middot; CIBIL: <strong>{{ cibil.score }} ({{ cibil.derived_cmr.cmr_rank }})</strong></div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Eligible Schemes</div><div class="val">{{ eligible_n }} / {{ rec.schemes|length }}</div></div>
    <div class="kpi"><div class="lbl">Best Indicative Rate</div><div class="val">{{ "%.2f"|format(best_rate) }}%</div></div>
    <div class="kpi"><div class="lbl">Max Eligible Ticket</div><div class="val">{{ max_ticket|inr }}</div></div>
  </div>
</div>
<div class="card">
  <h3 style="margin-top:0">Matched Credit-Linked Schemes (Mock Rule Engine)</h3>
  <table>
    <thead><tr><th>Scheme Code</th><th>Scheme Name</th><th>Category</th><th>Max Ticket</th><th>Collateral-Free</th><th>Rate</th><th>Status</th><th>Decision Basis</th></tr></thead>
    <tbody>
      {% for s in rec.schemes %}
      <tr>
        <td><code>{{ s.scheme_code }}</code></td>
        <td><strong>{{ s.scheme_name }}</strong></td>
        <td>{{ s.category }}</td>
        <td>{{ s.max_ticket_inr|inr }}</td>
        <td>{{ 'Yes' if s.collateral_free else 'No' }}</td>
        <td>{{ "%.2f"|format(s.indicative_rate_pct) }}%</td>
        <td><span class="badge {{ 'ok' if s.eligibility_status == 'ELIGIBLE' else ('warn' if s.eligibility_status == 'HOLD' else 'bad') }}">{{ s.eligibility_status }}</span></td>
        <td>{{ s.reason }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
""")

class EvalReq(BaseModel):
    pan: str
    requested_amount_inr: int = 2500000

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8102}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    gst = fetch_record("gst", selected["pan"])
    cibil = fetch_record("cibil", selected["pan"])
    elig = [s for s in rec["schemes"] if s["eligibility_status"] == "ELIGIBLE"]
    best_rate = min((s["indicative_rate_pct"] for s in elig), default=0.0)
    max_ticket = max((s["max_ticket_inr"] for s in elig), default=0)
    endpoints = [
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": f"/api/v1/schemes/{selected['pan']}", "desc": "Matched schemes for applicant"},
        {"method": "POST", "path": "/api/v1/schemes/evaluate", "desc": "Check ticket-size eligibility",
         "sample_body": {"pan": selected["pan"], "requested_amount_inr": 2500000}},
    ]
    return render_shell(
        PORTAL_ID,
        "Credit-Linked Scheme Eligibility Checker (Local Mock)",
        applicants,
        selected,
        BODY.render(rec=rec, gst=gst, cibil=cibil, eligible_n=len(elig), best_rate=best_rate, max_ticket=max_ticket),
        endpoints,
    )

@app.get("/api/v1/schemes/{pan}", dependencies=[Depends(require_key)])
def get_schemes(pan: str):
    rec = fetch_record(PORTAL_ID, pan)
    if not rec:
        raise HTTPException(404, f"PAN '{pan}' not found")
    return {"portal": "JanSamarth Portal (Mock)", "record": rec}

@app.post("/api/v1/schemes/evaluate", dependencies=[Depends(require_key)])
def eval_scheme(req: EvalReq):
    rec = fetch_record(PORTAL_ID, req.pan)
    if not rec:
        raise HTTPException(404, f"PAN '{req.pan}' not found")
    matched = [s for s in rec["schemes"] if s["eligibility_status"] == "ELIGIBLE" and s["max_ticket_inr"] >= req.requested_amount_inr]
    return {
        "portal": "JanSamarth Portal (Mock)",
        "pan": req.pan.upper(),
        "requested_amount_inr": req.requested_amount_inr,
        "matched_count": len(matched),
        "recommended_schemes": matched,
    }
