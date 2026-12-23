import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

sys.path.append(str(Path(__file__).resolve().parents[1]))
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_all_records, fetch_applicants, fetch_meta, fetch_record
from shared.ui import env, render_shell

PORTAL_ID = "gst"
app = FastAPI(title="GST Portal (Mock)", version="4.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

BODY = env.from_string("""
<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px">
    <div>
      <h2 style="margin:0">{{ rec.trade_name }}</h2>
      <div style="font-size:13px;color:#475569;margin-top:4px">
        GSTIN: <code>{{ rec.gstin }}</code> &middot; State: {{ rec.state }} ({{ rec.state_code }}) &middot; Filing Window: {{ meta.filing_window }}
      </div>
    </div>
    <span class="badge {{ 'ok' if rec.status == 'Active' else 'bad' }}">{{ rec.status|upper }}</span>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Declared Turnover</div><div class="val">&#8377;{{ "%.2f"|format(rec.annual_turnover_cr) }} Cr</div></div>
    <div class="kpi"><div class="lbl">Mod-36 Check Digit</div><div class="val" style="color:{{ '#166534' if rec.gstin_mod36_valid else '#b91c1c' }}">{{ 'VALID' if rec.gstin_mod36_valid else 'INVALID' }}</div></div>
    <div class="kpi"><div class="lbl">PAN Matches GSTIN</div><div class="val" style="color:{{ '#166534' if rec.pan_matches_gstin else '#b91c1c' }}">{{ 'YES' if rec.pan_matches_gstin else 'NO' }}</div></div>
  </div>
  {% if rec.gst_3b_bank_conflict_note %}
    <div class="alert warn"><strong>Conflict Alert:</strong> {{ rec.gst_3b_bank_conflict_note }}</div>
  {% endif %}
</div>
<div class="card">
  <h3 style="margin-top:0">Return Filing Status ({{ meta.filing_window }})</h3>
  <table>
    <thead><tr><th>Period</th><th>Month</th><th>GSTR-1</th><th>GSTR-3B</th></tr></thead>
    <tbody>
      {% for f in rec.filings %}
      <tr>
        <td><code>{{ f.period }}</code></td><td>{{ f.label }}</td>
        <td><span class="badge {{ 'ok' if f.gstr1_status == 'Filed' else ('warn' if 'Late' in f.gstr1_status else 'bad') }}">{{ f.gstr1_status }}</span></td>
        <td><span class="badge {{ 'ok' if f.gstr3b_status == 'Filed' else ('warn' if 'Late' in f.gstr3b_status else 'bad') }}">{{ f.gstr3b_status }}</span></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
<div class="card">
  <h3 style="margin-top:0">Derived Monthly Sales vs Bank GST 3B Debits</h3>
  <table>
    <thead><tr><th>Period</th><th>Bank Customer Credits</th><th>Bank GST 3B Debit</th><th>Estimated Taxable Sales</th></tr></thead>
    <tbody>
      {% for m in rec.derived_monthly_breakdown %}
      <tr>
        <td><code>{{ m.period }}</code></td>
        <td>{{ m.bank_customer_credits_inr|inr }}</td>
        <td>{{ m.bank_gst_3b_debit_inr|inr }}</td>
        <td>&#8377;{{ "%.4f"|format(m.estimated_taxable_sales_cr) }} Cr</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
""")

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8104}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    meta = fetch_meta(PORTAL_ID)
    endpoints = [
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": f"/api/v1/gst/{selected['gstin']}", "desc": "Lookup taxpayer by GSTIN or PAN"},
        {"method": "GET", "path": "/api/v1/gst", "desc": "List all 5 taxpayers"},
    ]
    return render_shell(PORTAL_ID, "Goods & Services Tax — Returns & Reconciliation (Local Mock)", applicants, selected, BODY.render(rec=rec, meta=meta), endpoints)

@app.get("/api/v1/gst", dependencies=[Depends(require_key)])
def list_gst():
    return {"portal": "GST Portal (Mock)", "meta": fetch_meta(PORTAL_ID), "records": fetch_all_records(PORTAL_ID)}

@app.get("/api/v1/gst/{identifier}", dependencies=[Depends(require_key)])
def get_gst(identifier: str):
    key = identifier.strip().upper()
    for r in fetch_all_records(PORTAL_ID):
        if r["pan"].upper() == key or r["gstin"].upper() == key:
            return {"portal": "GST Portal (Mock)", "meta": fetch_meta(PORTAL_ID), "record": r}
    raise HTTPException(404, f"GST record '{identifier}' not found")
