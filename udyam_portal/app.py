import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

sys.path.append(str(Path(__file__).resolve().parents[1]))
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_all_records, fetch_applicants, fetch_meta, fetch_record
from shared.ui import env, render_shell

PORTAL_ID = "udyam"
app = FastAPI(title="Udyam Registration Portal (Mock)", version="4.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

BODY = env.from_string("""
<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px">
    <div>
      <h2 style="margin:0">{{ rec.enterprise }}</h2>
      <div style="font-size:13px;color:#475569;margin-top:4px">
        Udyam No: <code>{{ rec.udyam_number }}</code> &middot; PAN: <code>{{ rec.pan }}</code> &middot; Owner: {{ rec.owner_name }}
      </div>
    </div>
    <span class="badge ok">{{ rec.classification|upper }} ENTERPRISE</span>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Investment (Plant)</div><div class="val">&#8377;{{ "%.2f"|format(rec.investment_cr) }} Cr</div></div>
    <div class="kpi"><div class="lbl">Annual Turnover</div><div class="val">&#8377;{{ "%.2f"|format(rec.turnover_cr) }} Cr</div></div>
    <div class="kpi"><div class="lbl">NIC Code</div><div class="val">{{ rec.nic_code }}</div></div>
    <div class="kpi"><div class="lbl">Employees</div><div class="val">{{ rec.employees }}</div></div>
    <div class="kpi"><div class="lbl">Registered</div><div class="val" style="font-size:16px">{{ rec.registered_date }}</div></div>
  </div>
  <div class="alert info"><strong>Classification Rule:</strong> {{ meta.classification_rule }} &mdash; {{ rec.portal_note }}</div>
</div>
<div class="card">
  <h3 style="margin-top:0">Notification S.O. 1364(E) Threshold Comparison</h3>
  <table>
    <thead><tr><th>Tier</th><th>Investment Limit</th><th>Turnover Limit</th><th>Applicant Fit</th></tr></thead>
    <tbody>
      {% for tier, lim in meta.limits_cr.items() %}
      <tr>
        <td><strong>{{ tier }}</strong></td>
        <td>Up to &#8377;{{ lim.investment }} Cr</td>
        <td>Up to &#8377;{{ lim.turnover }} Cr</td>
        <td>{% if rec.classification == tier %}<span class="badge ok">CURRENT TIER</span>{% else %}-{% endif %}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  <p style="font-size:13px;color:#334155;margin-bottom:0"><strong>Major Activity:</strong> {{ rec.activity }}</p>
</div>
""")

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8101}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    meta = fetch_meta(PORTAL_ID)
    endpoints = [
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": f"/api/v1/udyam/{selected['pan']}", "desc": "Lookup by PAN or Udyam number"},
        {"method": "GET", "path": "/api/v1/udyam", "desc": "List all 5 enterprises"},
    ]
    return render_shell(PORTAL_ID, "Ministry of MSME — Registration Lookup (Local Mock)", applicants, selected, BODY.render(rec=rec, meta=meta), endpoints)

@app.get("/api/v1/udyam", dependencies=[Depends(require_key)])
def list_udyam():
    return {"portal": "Udyam Registration Portal (Mock)", "meta": fetch_meta(PORTAL_ID), "records": fetch_all_records(PORTAL_ID)}

@app.get("/api/v1/udyam/{identifier}", dependencies=[Depends(require_key)])
def get_udyam(identifier: str):
    key = identifier.strip().upper()
    for r in fetch_all_records(PORTAL_ID):
        if r["pan"].upper() == key or r["udyam_number"].upper() == key:
            return {"portal": "Udyam Registration Portal (Mock)", "meta": fetch_meta(PORTAL_ID), "record": r}
    raise HTTPException(404, f"Udyam record '{identifier}' not found")
