import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

sys.path.append(str(Path(__file__).resolve().parents[1]))
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_applicants, fetch_record, get_conn, list_consents
from shared.ui import env, render_shell

PORTAL_ID = "digilocker"
app = FastAPI(title="DigiLocker (Mock)", version="4.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

BODY = env.from_string("""
<div class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
  <div>
    <h2 style="margin:0">{{ rec.name }} &mdash; {{ rec.business }}</h2>
    <div style="font-size:13px;color:#475569;margin-top:4px">
      PAN: <code>{{ rec.pan }}</code> &middot; Mobile: {{ rec.mobile }} &middot; Email: {{ rec.email }} &middot; Consent: <span class="badge ok">{{ rec.consent_status }}</span>
    </div>
  </div>
  <button class="btn" onclick="approveConsent('{{ rec.pan }}')">Log OAuth Consent</button>
</div>
<div id="consent-feedback" style="font-size:13px;color:#166534;font-weight:600;margin:-8px 0 12px 4px"></div>

<div class="card">
  <h3 style="margin-top:0">Issued Documents Wallet ({{ rec.documents|length }}) &mdash; PAN Card, Aadhaar e-KYC &amp; Business KYC</h3>
  <div class="grid2">
    {% for d in rec.documents %}
      {% set cls = 'pan' if d.doc_type == 'PANCR' else ('aadhaar' if d.doc_type == 'ADHAR' else ('bad' if not d.verified else 'other')) %}
      <div class="id-card {{ cls }}">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px">
          <div>
            <div style="font-size:11px;color:#64748b;font-weight:700">{{ d.issuer }}</div>
            <div style="font-size:16px;font-weight:800;margin-top:2px">{{ d.document }}</div>
          </div>
          <span class="badge {{ 'ok' if d.verified else 'bad' }}">{{ d.issued_status }}</span>
        </div>
        <div style="margin-top:8px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
          <code style="font-size:13px;font-weight:700">{{ d.number }}</code>
          <span class="watermark">{{ 'SYNTHETIC DEMO KYC' if d.data_origin == 'SYNTHETIC_DEMO_KYC' else 'MOCK RECORD' }}</span>
        </div>
        <div class="kv">
          {% for k, v in d.details.items() %}
            <div class="k">{{ k.replace('_', ' ')|title }}</div>
            <div class="v">{{ v }}</div>
          {% endfor %}
        </div>
        <div style="margin-top:10px;padding-top:8px;border-top:1px dashed #cbd5e1;font-size:11px;color:#64748b">
          URI: <code>{{ d.uri }}</code> &middot; API: <code>/api/v1/docs/{{ rec.pan }}/{{ d.doc_type }}</code>
        </div>
      </div>
    {% endfor %}
  </div>
</div>

<div class="card">
  <h3 style="margin-top:0">Recent Consent Grants</h3>
  {% if consents %}
  <table>
    <thead><tr><th>Consent ID</th><th>Requester</th><th>Scopes</th><th>Status</th><th>Timestamp (UTC)</th></tr></thead>
    <tbody>
      {% for c in consents %}
      <tr><td><code>{{ c.consent_id }}</code></td><td>{{ c.requester }}</td><td><code>{{ c.scopes_json }}</code></td><td><span class="badge ok">{{ c.status }}</span></td><td>{{ c.created_at }}</td></tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="font-size:13px;color:#64748b;margin:0">No OAuth consent tokens logged yet for {{ rec.name }}. Click <strong>Log OAuth Consent</strong> above or call <code>POST /api/v1/oauth/consent</code>.</p>
  {% endif %}
</div>

<script>
async function approveConsent(pan){
  const el = document.getElementById('consent-feedback');
  const key = (document.getElementById('pg-key') && document.getElementById('pg-key').value.trim()) || 'err404_dev_2026';
  try{
    const res = await fetch(new URL('api/v1/oauth/consent', window.location.href), {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-API-Key': key},
      body: JSON.stringify({pan, requester: 'MSME-Loan-Orchestrator', scopes: ['PANCR','ADHAR','UDYAM','GSTREG','BANKSTMT']})
    });
    const data = await res.json();
    if(!res.ok) throw new Error(data.detail || 'Consent error');
    el.style.color = '#166534';
    el.textContent = 'Consent logged: ' + data.consent_id + ' (' + data.status + ') — refresh to view in table.';
  }catch(e){
    el.style.color = '#b91c1c';
    el.textContent = e.message;
  }
}
</script>
""")

class ConsentReq(BaseModel):
    pan: str
    requester: str = "MSME-Loan-Orchestrator"
    scopes: list[str] = ["PANCR", "ADHAR", "UDYAM", "GSTREG", "BANKSTMT"]

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8103}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    consents = list_consents(selected["pan"])
    endpoints = [
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": f"/api/v1/docs/{selected['pan']}", "desc": "All DigiLocker documents (PAN + Aadhaar + KYC)"},
        {"method": "GET", "path": f"/api/v1/docs/{selected['pan']}/PANCR", "desc": "PAN Card structured JSON"},
        {"method": "GET", "path": f"/api/v1/docs/{selected['pan']}/ADHAR", "desc": "Aadhaar Card (masked e-KYC) JSON"},
        {"method": "POST", "path": "/api/v1/oauth/consent", "desc": "Create requester consent token",
         "sample_body": {"pan": selected["pan"], "requester": "MSME-Loan-Orchestrator", "scopes": ["PANCR", "ADHAR", "UDYAM"]}},
    ]
    return render_shell(PORTAL_ID, "Citizen & Entity Issued Document Wallet (Local Mock)", applicants, selected, BODY.render(rec=rec, consents=consents), endpoints)

@app.get("/api/v1/docs/{pan}", dependencies=[Depends(require_key)])
def get_all_docs(pan: str):
    rec = fetch_record(PORTAL_ID, pan)
    if not rec:
        raise HTTPException(404, f"PAN '{pan}' not found")
    return {"portal": "DigiLocker (Mock)", "record": rec}

@app.get("/api/v1/docs/{pan}/{doc_type}", dependencies=[Depends(require_key)])
def get_single_doc(pan: str, doc_type: str):
    rec = fetch_record(PORTAL_ID, pan)
    if not rec:
        raise HTTPException(404, f"PAN '{pan}' not found")
    match = next((d for d in rec["documents"] if d["doc_type"].upper() == doc_type.upper()), None)
    if not match:
        raise HTTPException(404, f"Document type '{doc_type}' not found for PAN '{pan}'")
    return {"portal": "DigiLocker (Mock)", "pan": rec["pan"], "name": rec["name"], "document": match}

@app.post("/api/v1/oauth/consent", dependencies=[Depends(require_key)])
def create_consent(req: ConsentReq):
    if not fetch_record(PORTAL_ID, req.pan):
        raise HTTPException(404, f"PAN '{req.pan}' not found")
    cid = f"CNS-{uuid.uuid4().hex[:8].upper()}"
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = get_conn(readonly=False)
    conn.execute(
        "INSERT INTO consent_logs (consent_id, pan, requester, scopes_json, status, created_at) VALUES (?,?,?,?,?,?)",
        (cid, req.pan.upper(), req.requester, json.dumps(req.scopes), "GRANTED", ts),
    )
    conn.commit()
    conn.close()
    return {"consent_id": cid, "pan": req.pan.upper(), "scopes": req.scopes, "status": "GRANTED", "created_at": ts}
