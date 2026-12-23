import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

sys.path.append(str(Path(__file__).resolve().parents[1]))
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_applicants, fetch_meta, fetch_record
from shared.ui import env, render_shell

PORTAL_ID = "cibil"
app = FastAPI(title="TransUnion CIBIL (Mock)", version="4.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

BODY = env.from_string("""
<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px">
    <div>
      <h2 style="margin:0">{{ rec.business }}</h2>
      <div style="font-size:13px;color:#475569;margin-top:4px">Borrower: {{ rec.name }} &middot; PAN: <code>{{ rec.pan }}</code> &middot; Risk Level: <strong>{{ rec.risk_level }}</strong></div>
    </div>
    <span class="badge {{ 'ok' if rec.score >= 730 else ('warn' if rec.score >= 650 else 'bad') }}">{{ rec.band|upper }} ({{ rec.derived_cmr.cmr_rank }})</span>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">CIBIL Score (300–900)</div><div class="val" style="color:{{ '#166534' if rec.score >= 730 else ('#b45309' if rec.score >= 650 else '#b91c1c') }}">{{ rec.score }}</div></div>
    <div class="kpi"><div class="lbl">MSME Rank</div><div class="val">{{ rec.derived_cmr.cmr_rank }}</div></div>
    <div class="kpi"><div class="lbl">Max DPD (vs PDF sum {{ rec.reported_dpd_sum }})</div><div class="val" style="color:{{ '#b91c1c' if rec.max_dpd >= 30 else '#166534' }}">{{ rec.max_dpd }}d</div></div>
    <div class="kpi"><div class="lbl">Hard Enquiries</div><div class="val">{{ rec.hard_inquiries }}</div></div>
    <div class="kpi"><div class="lbl">Write-offs / Settlements</div><div class="val">{{ rec.write_offs }} / {{ rec.settlements }}</div></div>
    <div class="kpi"><div class="lbl">Total EMI / Mo</div><div class="val">{{ rec.total_emi_inr|inr }}</div></div>
  </div>
  {% set cmr_num = rec.derived_cmr.cmr_rank.split('-')[1]|int %}
  <div class="scale">
    {% for i in range(1, 11) %}
      {% set bg = '#15803d' if i <= 3 else ('#b45309' if i <= 6 else '#b91c1c') %}
      <div class="step {{ 'on' if i == cmr_num else '' }}" style="{{ ('background:' ~ bg) if i == cmr_num else '' }}">CMR-{{ i }}</div>
    {% endfor %}
  </div>
  <p style="font-size:12px;color:#475569;margin-bottom:0"><strong>CMR Rationale:</strong> {{ rec.derived_cmr.rationale }}</p>
  {% for n in rec.data_quality_notes %}
    <div class="alert warn"><strong>Data Quality Note:</strong> {{ n }}</div>
  {% endfor %}
</div>
<div class="card">
  <h3 style="margin-top:0">Active Credit Accounts (Sanctioned: {{ rec.total_sanctioned_inr|inr }} &middot; Balance: {{ rec.total_balance_inr|inr }})</h3>
  <table>
    <thead><tr><th>Account Type</th><th>Opened</th><th>Sanctioned</th><th>Balance</th><th>EMI / Mo</th><th>DPD</th><th>Status</th></tr></thead>
    <tbody>
      {% for a in rec.accounts %}
      <tr>
        <td>{{ a.account_type }}</td>
        <td>{{ a.opened_date }}</td>
        <td>{{ a.sanctioned_inr|inr }}</td>
        <td>{{ a.balance_inr|inr }}</td>
        <td>{{ a.emi_inr|inr }}</td>
        <td style="font-weight:700;color:{{ '#b91c1c' if a.dpd > 0 else '#166534' }}">{{ a.dpd }}</td>
        <td><span class="badge ok">{{ a.status }}</span></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
""")

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8106}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    meta = fetch_meta(PORTAL_ID)
    endpoints = [
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": f"/api/v1/cibil/{selected['pan']}", "desc": "CIBIL score, CMR rank & tradelines"},
    ]
    return render_shell(PORTAL_ID, "Credit Score, CMR Rank & Tradelines (Local Mock)", applicants, selected, BODY.render(rec=rec, meta=meta), endpoints)

@app.get("/api/v1/cibil/{pan}", dependencies=[Depends(require_key)])
def get_cibil(pan: str):
    rec = fetch_record(PORTAL_ID, pan)
    if not rec:
        raise HTTPException(404, f"CIBIL report for PAN '{pan}' not found")
    return {"portal": "TransUnion CIBIL (Mock)", "meta": fetch_meta(PORTAL_ID), "record": rec}
