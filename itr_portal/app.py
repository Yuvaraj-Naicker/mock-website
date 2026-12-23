import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse

sys.path.append(str(Path(__file__).resolve().parents[1]))
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_applicants, fetch_meta, fetch_record
from shared.ui import env, render_shell

PORTAL_ID = "itr"
app = FastAPI(title="Income Tax e-Filing Portal (Mock)", version="4.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

BODY = env.from_string("""
<div class="card">
  <h2 style="margin:0">{{ rec.business }}</h2>
  <div style="font-size:13px;color:#475569;margin-top:4px">PAN: <code>{{ rec.pan }}</code> &middot; {{ rec.entity_type }}</div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">DSCR (Latest)</div><div class="val">{{ "%.2f"|format(rec.latest_ratios.dscr) }}x</div></div>
    <div class="kpi"><div class="lbl">FOIR</div><div class="val">{{ "%.2f"|format(rec.latest_ratios.foir_pct) }}%</div></div>
    <div class="kpi"><div class="lbl">Current Ratio</div><div class="val">{{ "%.2f"|format(rec.latest_ratios.current_ratio) }}x</div></div>
    <div class="kpi"><div class="lbl">Debt / Equity</div><div class="val">{{ "%.2f"|format(rec.latest_ratios.debt_to_equity) }}</div></div>
    <div class="kpi"><div class="lbl">Net Profit Margin</div><div class="val">{{ "%.2f"|format(rec.latest_ratios.net_profit_margin_pct) }}%</div></div>
    <div class="kpi"><div class="lbl">Turnover vs Bank</div><div class="val" style="color:{{ '#b91c1c' if rec.turnover_variance_vs_bank_pct|abs > 5 else '#166534' }}">{{ "%+.2f"|format(rec.turnover_variance_vs_bank_pct) }}%</div></div>
  </div>
  <div class="alert info"><strong>Tax Framework Note:</strong> {{ meta.ay_framework_note }} &mdash; <em>{{ rec.applicable_regime_note }}</em></div>
  <div class="alert warn"><strong>Demo Data Disclaimer:</strong> {{ rec.disclaimer }}</div>
</div>
<div class="card">
  <h3 style="margin-top:0">Filed Returns (AY 2024-25 to AY 2026-27)</h3>
  <table>
    <thead><tr><th>AY / FY</th><th>Form</th><th>Ack No</th><th>Filed Date</th><th>Turnover</th><th>EBITDA</th><th>PAT</th><th>Tax Paid</th><th>Net Worth</th><th>44AB Audit</th></tr></thead>
    <tbody>
      {% for f in rec.annual_filings %}
      <tr>
        <td><strong>{{ f.assessment_year }}</strong><br><small>{{ f.financial_year }}</small></td>
        <td><code>{{ f.itr_form }}</code></td>
        <td><code>{{ f.acknowledgement_no }}</code></td>
        <td>{{ f.filing_date }}</td>
        <td>{{ f.gross_receipts_turnover_inr|inr }}</td>
        <td>{{ f.ebitda_inr|inr }}</td>
        <td>{{ f.net_profit_pat_inr|inr }}</td>
        <td>{{ f.tax_paid_inr|inr }}</td>
        <td>{{ f.net_worth_inr|inr }}</td>
        <td><span class="badge {{ 'warn' if f.tax_audit_44ab else 'info' }}">{{ 'YES' if f.tax_audit_44ab else 'NO' }}</span></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
""")

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8105}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    meta = fetch_meta(PORTAL_ID)
    endpoints = [
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": f"/api/v1/itr/{selected['pan']}", "desc": "3-year ITR filings & financial ratios"},
    ]
    return render_shell(PORTAL_ID, "Income Tax Department — Return Verification (Local Mock)", applicants, selected, BODY.render(rec=rec, meta=meta), endpoints)

@app.get("/api/v1/itr/{pan}", dependencies=[Depends(require_key)])
def get_itr(pan: str):
    rec = fetch_record(PORTAL_ID, pan)
    if not rec:
        raise HTTPException(404, f"ITR record for PAN '{pan}' not found")
    return {"portal": "Income Tax e-Filing Portal (Mock)", "meta": fetch_meta(PORTAL_ID), "record": rec}
