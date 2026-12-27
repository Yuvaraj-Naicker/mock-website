import csv
import io
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, StreamingResponse

sys.path.append(str(Path(__file__).resolve().parents[1]))
from bank_portal.evidence import get_evidence
from shared.auth import build_key_admin_router, make_auth_dependency
from shared.db import fetch_all_records, fetch_applicants, fetch_meta, fetch_record
from shared.ui import env, render_shell

PORTAL_ID = "bank"
app = FastAPI(title="Demo Bank of India — Statement Viewer (Mock)", version="5.0.0")
app.include_router(build_key_admin_router(PORTAL_ID))
require_key = make_auth_dependency(PORTAL_ID)

app.add_api_route("/api/v1/bank/{identifier}/evidence/{view}", get_evidence, methods=["GET"])

BODY = env.from_string("""
<div class="card">
  <h3>Underwriting evidence · Synthetic preview</h3>
  <p>Review unresolved records before exporting a sample forecast. These files cannot verify a loan application.</p>
  <label>Forecast term <select id="evidence-term">
    {% for term in [24,36,48,60] %}<option value="{{ term }}" {% if term == 36 %}selected{% endif %}>{{ term }} months</option>{% endfor %}
  </select></label>
  <label>All-portal key <input type="password" id="evidence-key" autocomplete="off"></label>
  <button type="button" onclick="openEvidence('review')">Review gaps</button>
  <button type="button" onclick="openEvidence('supplement')">Download sample JSON</button>
  {% if rec.pan in ['ZZZPM0002A', 'ZZZPS0004A'] %}
  <hr>
  <h3>New business · Pilot Works {{ 2 if rec.pan == 'ZZZPM0002A' else 4 }}</h3>
  <p>Compare monthly purchase orders with simulated buyer confirmations. This 36-month exercise is independent of the historical account and cannot approve a loan.</p>
  <button type="button" onclick="openEvidence('venture')">View new business dataset</button>
  {% endif %}
  <div id="evidence-summary" style="margin-top:12px;white-space:pre-line"></div>
  <pre id="evidence-result" role="status" style="max-height:320px;overflow:auto;white-space:pre-wrap"></pre>
</div>
<script>
async function openEvidence(view) {
  const output = document.getElementById('evidence-result');
  const summary = document.getElementById('evidence-summary');
  summary.textContent = '';
  const key = document.getElementById('evidence-key').value.trim();
  const term = view === 'venture' ? '36' : document.getElementById('evidence-term').value;
  if (!key) { output.textContent = 'Enter an all-portal demo key.'; return; }
  output.textContent = 'Loading…';
  try {
    const path = 'api/v1/bank/{{ rec.pan }}/evidence/' + view + '?months=' + term;
    const res = await fetch(appUrl(path), {headers: {'X-API-Key':key},cache:'no-store'});
    const data = await res.json();
    if (!res.ok) { output.textContent = JSON.stringify(data.detail); return; }
    if (view === 'venture') {
      const inr = n => '₹' + n.toLocaleString('en-IN');
      summary.textContent = [
        data.business + ' · ' + (data.scenario === 'clean' ? 'Clean sample' : 'Simulated fraud · inflated order'),
        'Declared ' + inr(data.monthly_sales_inr) + ' · Confirmed ' + inr(data.confirmed_inr) + ' · Difference ' + inr(data.unconfirmed_inr),
        ...data.monthly_orders.map(o => o.reference + ' · ' + o.buyer + ' · ' + inr(o.declared_inr) + ' claimed / ' + inr(o.confirmed_inr) + ' confirmed'),
        'Linked account flags · ' + data.linked_history.flagged_ids.length
      ].join(String.fromCharCode(10));
      output.textContent = JSON.stringify(data,null,2);
      return;
    }
    if (view === 'review') {
      const lines = [
        data.project_id + ' · ' + data.as_of,
        'GST ' + data.gst_status + ' · ' + data.filing_exceptions.length + ' filing exceptions',
        'Unverified documents · ' + (data.unverified_documents.join(', ') || 'None recorded'),
        'Bank flags · ' + data.flagged_ids.length + '    Zero-value events · ' + data.zero_event_ids.length,
        'Bureau · ' + data.max_dpd + ' days overdue · ' + data.settlements + ' settlements',
        'Facility balances · ' + (data.facility_conflict ? 'Reconciliation required' : 'Matching totals by facility size'),
        'Independent confirmations requested · ' + data.confirmation_requests.length
      ];
      if (data.venture) lines.push('Venture · ' + data.venture.required.join(', '));
      if (data.unscheduled_facilities.length) lines.push('Missing schedules · ' + data.unscheduled_facilities.join(', '));
      summary.textContent = lines.join(String.fromCharCode(10));
      output.textContent = JSON.stringify(data,null,2);
      return;
    }
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
    link.download = data.project_id + '.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    output.textContent = 'Downloaded ' + link.download + ' · illustrative data only';
  } catch { output.textContent = 'Evidence unavailable. Check the connection and try again.'; }
}
</script>
<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px">
    <div>
      <h2 style="margin:0">{{ rec.business }} &mdash; {{ rec.bank_name }}</h2>
      <div style="font-size:13px;color:#475569;margin-top:4px">
        Holder: {{ rec.name }} &middot; PAN: <code>{{ rec.pan }}</code> &middot;
        A/C: <code>{{ rec.account_number }}</code> &middot; IFSC: <code>{{ rec.ifsc }}</code> &middot;
        Type: {{ rec.account_type }}
      </div>
      <div style="font-size:12px;color:#64748b;margin-top:4px">
        Statement Period: {{ rec.statement_period }} &middot; Snapshot As-Of: <code>{{ meta.as_of_date }}</code>
      </div>
    </div>
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
      {% if rec.anomalies_count > 0 %}
        <span class="badge bad">{{ rec.anomalies_count }} ANOMALIES</span>
      {% else %}
        <span class="badge ok">0 ANOMALIES</span>
      {% endif %}
      <span class="badge info">{{ rec.transactions|length }} TXNS</span>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="lbl">Opening Balance</div><div class="val">{{ rec.opening_balance_inr|inr }}</div></div>
    <div class="kpi"><div class="lbl">Closing Balance</div><div class="val">{{ rec.closing_balance_inr|inr }}</div></div>
    <div class="kpi"><div class="lbl">Avg Monthly Bal (ABB)</div><div class="val">{{ rec.average_monthly_closing_balance_inr|inr }}</div></div>
    <div class="kpi"><div class="lbl">6M Total Credits</div><div class="val" style="color:#15803d">{{ rec.total_credits_6m_inr|inr }}</div></div>
    <div class="kpi"><div class="lbl">6M Total Debits</div><div class="val" style="color:#b91c1c">{{ rec.total_debits_6m_inr|inr }}</div></div>
    <div class="kpi"><div class="lbl">Net Surplus (6M)</div><div class="val">{{ rec.net_surplus_6m_inr|inr }}</div></div>
    <div class="kpi"><div class="lbl">Cash Deposits (% Cr)</div><div class="val">{{ rec.cash_deposits_6m_inr|inr }} <span style="font-size:12px;font-weight:600;color:#64748b">({{ "%.2f"|format(rec.cash_to_credits_pct) }}%)</span></div></div>
    <div class="kpi"><div class="lbl">Annualized Cust Cr</div><div class="val">&#8377;{{ "%.2f"|format(rec.annualized_customer_credits_cr) }} Cr</div></div>
  </div>

  {% if rec.anomalies_count > 0 %}
    <div class="alert bad">
      <strong>Fraud / Risk Signals Detected ({{ rec.anomalies_count }}):</strong>
      {% for sev, cnt in sev_counts.items() %}
        <span class="badge {{ 'crit' if sev == 'CRITICAL' else ('bad' if sev == 'HIGH' else 'warn') }}" style="margin-left:4px">{{ sev }}: {{ cnt }}</span>
      {% endfor %}
      &mdash; Use the <strong>Filter</strong> below or call <code>GET /api/v1/bank/{{ rec.pan }}/anomalies</code>.
    </div>
  {% endif %}
  {% if rec.post_as_of_count > 0 %}
    <div class="alert warn">
      <strong>Data Quality Note:</strong> {{ rec.post_as_of_count }} transaction(s) carry dates after PDF snapshot date <code>{{ meta.as_of_date }}</code> (<code>POST_AS_OF_DATE</code>).
      {% if upi_artifact_count > 0 %} {{ upi_artifact_count }} transaction(s) flagged <code>UPI_LIMIT_ARTIFACT</code>.{% endif %}
      {% if bal_contra_count > 0 %} {{ bal_contra_count }} transaction(s) flagged <code>BALANCE_CONTRADICTION</code>.{% endif %}
    </div>
  {% endif %}
</div>

<div class="card">
  <h3 style="margin-top:0">Monthly Cashflow Summary (Jul 2026 &ndash; Dec 2026)</h3>
  <div class="tbl-wrap">
  <table>
    <thead>
      <tr>
        <th>Month</th>
        <th class="num">Total Credits</th>
        <th class="num">Total Debits</th>
        <th class="num">Net Flow</th>
        <th>Credits vs Debits</th>
        <th class="num">Closing Balance</th>
      </tr>
    </thead>
    <tbody>
      {% for m in rec.monthly_summary %}
      {% set net = m.credits_inr - m.debits_inr %}
      {% set cr_pct = ((m.credits_inr / max_month_flow) * 100) if max_month_flow > 0 else 0 %}
      {% set dr_pct = ((m.debits_inr / max_month_flow) * 100) if max_month_flow > 0 else 0 %}
      <tr>
        <td><code>{{ m.month }}</code></td>
        <td class="num credit">{{ m.credits_inr|inr }}</td>
        <td class="num debit">{{ m.debits_inr|inr }}</td>
        <td class="num" style="font-weight:700;color:{{ '#15803d' if net >= 0 else '#b91c1c' }}">{{ net|inr }}</td>
        <td>
          <div class="mini-bars">
            <div class="mbar cr" style="width:{{ "%.1f"|format(cr_pct) }}%" title="Credits {{ m.credits_inr|inr }}"></div>
            <div class="mbar dr" style="width:{{ "%.1f"|format(dr_pct) }}%" title="Debits {{ m.debits_inr|inr }}"></div>
          </div>
        </td>
        <td class="num"><strong>{{ m.closing_balance_inr|inr }}</strong></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  </div>
</div>

<div class="card">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px">
    <h3 style="margin:0">Transaction Ledger</h3>
    <span id="txn-count" class="badge info">Showing {{ rec.transactions|length }} of {{ rec.transactions|length }}</span>
  </div>

  <div class="filter-bar">
    <div>
      <label for="f-month">Month</label>
      <select id="f-month" onchange="applyTxFilters()">
        <option value="">All Months</option>
        {% for m in months %}<option value="{{ m }}">{{ m }}</option>{% endfor %}
      </select>
    </div>
    <div>
      <label for="f-channel">Channel</label>
      <select id="f-channel" onchange="applyTxFilters()">
        <option value="">All Channels</option>
        {% for ch in channels %}<option value="{{ ch }}">{{ ch }}</option>{% endfor %}
      </select>
    </div>
    <div>
      <label for="f-flag">Risk / Quality Filter</label>
      <select id="f-flag" onchange="applyTxFilters()">
        <option value="all">All Transactions</option>
        <option value="anomaly">Anomalies Only</option>
        <option value="any_flag">Any Flag (Anomaly or DQ)</option>
        <option value="post_as_of">Post-As-Of Date</option>
        <option value="upi_limit">UPI Limit Artifact</option>
        <option value="bal_contra">Balance Contradiction</option>
      </select>
    </div>
    <div>
      <label for="f-search">Search Counterparty / Description / Txn ID</label>
      <input id="f-search" placeholder="e.g. Apex, EMI, RTGS, TXN-0001-0040" oninput="applyTxFilters()">
    </div>
    <div>
      <button class="btn sec" type="button" onclick="resetTxFilters()">Reset</button>
    </div>
  </div>

  <div class="tbl-wrap">
    <table id="txn-table">
      <thead>
        <tr>
          <th>Txn ID</th>
          <th>Date / Time</th>
          <th>Channel</th>
          <th>Counterparty &amp; Description</th>
          <th class="num">Credit (INR)</th>
          <th class="num">Debit (INR)</th>
          <th class="num">Balance (INR)</th>
          <th>Flags / Anomaly</th>
        </tr>
      </thead>
      <tbody>
        {% for t in rec.transactions %}
        {% set has_anom = t.anomaly is not none %}
        {% set has_dq = t.data_quality_flags|length > 0 %}
        {% set dq_joined = t.data_quality_flags|join(' | ') %}
        <tr class="{{ 'row-anom' if has_anom else ('row-flag' if has_dq else '') }}"
            data-month="{{ t.date[:7] }}"
            data-channel="{{ t.channel }}"
            data-anom="{{ '1' if has_anom else '0' }}"
            data-dq="{{ '1' if has_dq else '0' }}"
            data-post="{{ '1' if 'POST_AS_OF_DATE' in dq_joined else '0' }}"
            data-upi="{{ '1' if 'UPI_LIMIT_ARTIFACT' in dq_joined else '0' }}"
            data-bal="{{ '1' if 'BALANCE_CONTRADICTION' in dq_joined else '0' }}"
            data-search="{{ (t.txn_id ~ ' ' ~ t.counterparty ~ ' ' ~ t.description ~ ' ' ~ (t.anomaly.code if has_anom else '') ~ ' ' ~ (t.anomaly.reason if has_anom else '') ~ ' ' ~ dq_joined)|lower }}">
          <td><code>{{ t.txn_id }}</code></td>
          <td style="white-space:nowrap">{{ t.date }}<br><small style="color:#64748b">{{ t.time }}</small></td>
          <td><span class="badge info">{{ t.channel }}</span></td>
          <td><strong>{{ t.counterparty }}</strong><br><small style="color:#475569">{{ t.description }}</small></td>
          <td class="num credit">{{ t.credit_inr|inr if t.credit_inr > 0 else '-' }}</td>
          <td class="num debit">{{ t.debit_inr|inr if t.debit_inr > 0 else '-' }}</td>
          <td class="num">{{ t.balance_inr|inr }}</td>
          <td style="min-width:210px">
            {% if has_anom %}
              <span class="badge {{ 'crit' if t.anomaly.severity == 'CRITICAL' else ('bad' if t.anomaly.severity == 'HIGH' else 'warn') }}">{{ t.anomaly.severity }}: {{ t.anomaly.code }}</span>
              <div style="font-size:11px;color:#7f1d1d;margin-top:3px">{{ t.anomaly.reason }}</div>
            {% endif %}
            {% for fl in t.data_quality_flags %}
              <div style="font-size:11px;color:#92400e;margin-top:3px"><span class="badge warn">{{ fl.split(':')[0] }}</span> {{ fl.split(':', 1)[1].strip() if ':' in fl else '' }}</div>
            {% endfor %}
            {% if not has_anom and not has_dq %}<span style="color:#94a3b8;font-size:12px">Clean</span>{% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</div>

<script>
function applyTxFilters(){
  const m = document.getElementById('f-month').value;
  const ch = document.getElementById('f-channel').value;
  const fl = document.getElementById('f-flag').value;
  const q = document.getElementById('f-search').value.trim().toLowerCase();
  const rows = document.querySelectorAll('#txn-table tbody tr');
  let shown = 0;
  rows.forEach(tr => {
    let ok = true;
    if(m && tr.dataset.month !== m) ok = false;
    if(ok && ch && tr.dataset.channel !== ch) ok = false;
    if(ok && fl === 'anomaly' && tr.dataset.anom !== '1') ok = false;
    if(ok && fl === 'any_flag' && tr.dataset.anom !== '1' && tr.dataset.dq !== '1') ok = false;
    if(ok && fl === 'post_as_of' && tr.dataset.post !== '1') ok = false;
    if(ok && fl === 'upi_limit' && tr.dataset.upi !== '1') ok = false;
    if(ok && fl === 'bal_contra' && tr.dataset.bal !== '1') ok = false;
    if(ok && q && !tr.dataset.search.includes(q)) ok = false;
    tr.style.display = ok ? '' : 'none';
    if(ok) shown += 1;
  });
  document.getElementById('txn-count').textContent = 'Showing ' + shown + ' of ' + rows.length;
}
function resetTxFilters(){
  document.getElementById('f-month').value = '';
  document.getElementById('f-channel').value = '';
  document.getElementById('f-flag').value = 'all';
  document.getElementById('f-search').value = '';
  applyTxFilters();
}
</script>
""")

def _find_account(identifier: str) -> dict | None:
    key = identifier.strip().upper()
    for r in fetch_all_records(PORTAL_ID):
        if r["pan"].upper() == key or r["account_number"].upper() == key:
            return r
    return None

def _filter_txns(
    txns: list[dict],
    month: str | None = None,
    channel: str | None = None,
    anomalies_only: bool = False,
    flagged_only: bool = False,
    search: str | None = None,
) -> list[dict]:
    out = []
    q = search.strip().lower() if search else ""
    ch = channel.strip().upper() if channel else ""
    mo = month.strip() if month else ""
    for t in txns:
        if mo and not t["date"].startswith(mo):
            continue
        if ch and t["channel"].upper() != ch:
            continue
        if anomalies_only and not t.get("anomaly"):
            continue
        if flagged_only and not (t.get("anomaly") or t.get("data_quality_flags")):
            continue
        if q:
            hay = " ".join([
                t.get("txn_id", ""),
                t.get("counterparty", ""),
                t.get("description", ""),
                (t.get("anomaly") or {}).get("code", ""),
                (t.get("anomaly") or {}).get("reason", ""),
                " ".join(t.get("data_quality_flags", [])),
            ]).lower()
            if q not in hay:
                continue
        out.append(t)
    return out

def _strip_txns(rec: dict) -> dict:
    summary = {k: v for k, v in rec.items() if k != "transactions"}
    summary["transactions_count"] = len(rec.get("transactions", []))
    return summary

@app.get("/api/v1/health")
def health():
    return {"portal": PORTAL_ID, "status": "ok", "port": 8107}

@app.get("/", response_class=HTMLResponse)
def home(pan: str = "ZZZPY0001A"):
    applicants = fetch_applicants()
    selected = next((a for a in applicants if a["pan"] == pan.upper()), applicants[0])
    rec = fetch_record(PORTAL_ID, selected["pan"])
    meta = fetch_meta(PORTAL_ID)
    txns = rec.get("transactions", [])
    months = sorted({t["date"][:7] for t in txns})
    channels = sorted({t["channel"] for t in txns})
    max_month_flow = max(
        (max(m["credits_inr"], m["debits_inr"]) for m in rec.get("monthly_summary", [])),
        default=1,
    )
    sev_counts: dict[str, int] = {}
    upi_artifact_count = 0
    bal_contra_count = 0
    for t in txns:
        if t.get("anomaly"):
            sev = t["anomaly"].get("severity", "HIGH")
            sev_counts[sev] = sev_counts.get(sev, 0) + 1
        dq = " ".join(t.get("data_quality_flags", []))
        if "UPI_LIMIT_ARTIFACT" in dq:
            upi_artifact_count += 1
        if "BALANCE_CONTRADICTION" in dq:
            bal_contra_count += 1
    endpoints = [
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}/evidence/review", "desc": "Evidence gaps (all-portal key)"},
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}/evidence/supplement", "desc": "Sample supplement (all-portal key)"},
        {"method": "GET", "path": "/api/v1/health", "desc": "Public health check"},
        {"method": "GET", "path": "/api/v1/bank", "desc": "All 5 account summaries (compact)"},
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}/summary", "desc": "6M summary & monthly cashflows"},
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}/transactions", "desc": "Full transaction ledger (filterable)"},
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}/anomalies", "desc": "Anomalies & data-quality flags"},
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}", "desc": "Complete statement JSON (summary + ledger)"},
        {"method": "GET", "path": f"/api/v1/bank/{selected['pan']}/statement.csv", "desc": "Download statement CSV"},
    ]
    body_html = BODY.render(
        rec=rec,
        meta=meta,
        months=months,
        channels=channels,
        max_month_flow=max_month_flow,
        sev_counts=sev_counts,
        upi_artifact_count=upi_artifact_count,
        bal_contra_count=bal_contra_count,
    )
    return render_shell(PORTAL_ID, "Bank Statement Viewer & Transaction Ledger (Local Mock)", applicants, selected, body_html, endpoints)

@app.get("/api/v1/bank", dependencies=[Depends(require_key)])
def list_bank_accounts():
    return {
        "portal": "Demo Bank of India — Statement Viewer (Mock)",
        "meta": fetch_meta(PORTAL_ID),
        "records": [_strip_txns(r) for r in fetch_all_records(PORTAL_ID)],
    }

@app.get("/api/v1/bank/{identifier}", dependencies=[Depends(require_key)])
def get_bank_statement(
    identifier: str,
    month: str | None = Query(None, description="Filter YYYY-MM"),
    channel: str | None = Query(None, description="Filter channel (NEFT, RTGS, UPI, CASH, ...)"),
    anomalies_only: bool = Query(False),
    flagged_only: bool = Query(False),
    search: str | None = Query(None),
    include_transactions: bool = Query(True),
):
    rec = _find_account(identifier)
    if not rec:
        raise HTTPException(404, f"Bank account '{identifier}' not found")
    payload = _strip_txns(rec)
    if include_transactions:
        filtered = _filter_txns(rec["transactions"], month=month, channel=channel, anomalies_only=anomalies_only, flagged_only=flagged_only, search=search)
        payload["returned_transactions_count"] = len(filtered)
        payload["transactions"] = filtered
    return {
        "portal": "Demo Bank of India — Statement Viewer (Mock)",
        "meta": fetch_meta(PORTAL_ID),
        "record": payload,
    }

@app.get("/api/v1/bank/{identifier}/summary", dependencies=[Depends(require_key)])
def get_bank_summary(identifier: str):
    rec = _find_account(identifier)
    if not rec:
        raise HTTPException(404, f"Bank account '{identifier}' not found")
    return {
        "portal": "Demo Bank of India — Statement Viewer (Mock)",
        "meta": fetch_meta(PORTAL_ID),
        "record": _strip_txns(rec),
    }

@app.get("/api/v1/bank/{identifier}/transactions", dependencies=[Depends(require_key)])
def get_bank_transactions(
    identifier: str,
    month: str | None = Query(None),
    channel: str | None = Query(None),
    anomalies_only: bool = Query(False),
    flagged_only: bool = Query(False),
    search: str | None = Query(None),
):
    rec = _find_account(identifier)
    if not rec:
        raise HTTPException(404, f"Bank account '{identifier}' not found")
    filtered = _filter_txns(rec["transactions"], month=month, channel=channel, anomalies_only=anomalies_only, flagged_only=flagged_only, search=search)
    return {
        "portal": "Demo Bank of India — Statement Viewer (Mock)",
        "pan": rec["pan"],
        "account_number": rec["account_number"],
        "total_transactions": len(rec["transactions"]),
        "returned_count": len(filtered),
        "transactions": filtered,
    }

@app.get("/api/v1/bank/{identifier}/anomalies", dependencies=[Depends(require_key)])
def get_bank_anomalies(identifier: str):
    rec = _find_account(identifier)
    if not rec:
        raise HTTPException(404, f"Bank account '{identifier}' not found")
    anomalies = [t for t in rec["transactions"] if t.get("anomaly")]
    dq_flagged = [t for t in rec["transactions"] if t.get("data_quality_flags")]
    return {
        "portal": "Demo Bank of India — Statement Viewer (Mock)",
        "pan": rec["pan"],
        "account_number": rec["account_number"],
        "anomalies_count": len(anomalies),
        "data_quality_flagged_count": len(dq_flagged),
        "anomalies": anomalies,
        "data_quality_flagged": dq_flagged,
    }

@app.get("/api/v1/bank/{identifier}/statement.csv", dependencies=[Depends(require_key)])
def download_bank_csv(
    identifier: str,
    month: str | None = Query(None),
    channel: str | None = Query(None),
    anomalies_only: bool = Query(False),
):
    rec = _find_account(identifier)
    if not rec:
        raise HTTPException(404, f"Bank account '{identifier}' not found")
    rows = _filter_txns(rec["transactions"], month=month, channel=channel, anomalies_only=anomalies_only)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["txn_id", "date", "time", "channel", "counterparty", "description", "credit_inr", "debit_inr", "balance_inr", "anomaly_code", "anomaly_severity", "anomaly_reason", "data_quality_flags"])
    for t in rows:
        a = t.get("anomaly") or {}
        writer.writerow([
            t["txn_id"], t["date"], t["time"], t["channel"], t["counterparty"], t["description"],
            t["credit_inr"], t["debit_inr"], t["balance_inr"],
            a.get("code", ""), a.get("severity", ""), a.get("reason", ""),
            " | ".join(t.get("data_quality_flags", [])),
        ])
    buf.seek(0)
    filename = f"{rec['pan']}_{rec['account_number']}_statement.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
