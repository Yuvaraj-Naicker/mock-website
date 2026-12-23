import json
from jinja2 import Environment, select_autoescape
from shared.db import PORTAL_REGISTRY, STARTER_DEV_KEY

env = Environment(autoescape=select_autoescape(["html"]))

def fmt_inr(val) -> str:
    try:
        n = int(round(float(val)))
    except (TypeError, ValueError):
        return str(val)
    neg = n < 0
    s = str(abs(n))
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        s = ",".join(groups) + "," + last3
    return ("-" if neg else "") + "₹" + s

env.filters["inr"] = fmt_inr

SHELL_TEMPLATE = env.from_string("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ portal.name }} (Mock) | Local Sandbox</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='8' fill='{{ portal.color|replace('#','%23') }}'/><text x='16' y='21' font-size='13' font-weight='700' text-anchor='middle' fill='white' font-family='sans-serif'>{{ portal.code }}</text></svg>">
<style>
  :root{--brand:{{ portal.color }};--accent:{{ portal.accent }};--bg:#f1f5f9;--card:#ffffff;--ink:#0f172a;--muted:#475569;--line:#e2e8f0}
  *{box-sizing:border-box}
  body{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
  .mock-banner{background:#0f172a;color:#e2e8f0;font-size:11px;padding:7px 20px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
  .mock-tag{background:#f59e0b;color:#111827;font-weight:800;padding:2px 7px;border-radius:4px;margin-right:8px;letter-spacing:.03em}
  .portal-switcher a{color:#cbd5e1;text-decoration:none;margin-left:6px;padding:3px 8px;border-radius:5px;font-size:11px;display:inline-block}
  .portal-switcher a:hover{background:rgba(255,255,255,.12);color:#fff}
  .portal-switcher a.curr{background:var(--accent);color:#0f172a;font-weight:700}
  header{background:var(--brand);color:#fff;border-bottom:4px solid var(--accent);padding:16px 24px}
  .head-inner{max-width:1180px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}
  .brand-row{display:flex;align-items:center;gap:12px}
  .brand-badge{width:42px;height:42px;border-radius:10px;background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.3);display:flex;align-items:center;justify-content:center;font-weight:800;font-size:15px}
  header h1{margin:0;font-size:20px}
  header p{margin:3px 0 0;font-size:12px;opacity:.88}
  header a.docs-link{color:#fff;background:rgba(255,255,255,.16);padding:2px 8px;border-radius:4px;text-decoration:none;font-weight:600}
  .tabs{display:flex;gap:6px;flex-wrap:wrap}
  .tab-btn{border:1px solid rgba(255,255,255,.3);background:rgba(255,255,255,.1);color:#fff;padding:8px 14px;border-radius:8px;font-size:13px;font-weight:600;cursor:pointer}
  .tab-btn.active{background:#fff;color:var(--brand);border-color:#fff}
  main{max-width:1180px;margin:20px auto;padding:0 20px 44px}
  .card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px;margin-bottom:16px;box-shadow:0 1px 3px rgba(15,23,42,.05)}
  .app-bar{display:flex;gap:8px;flex-wrap:wrap}
  .app-bar a{text-decoration:none;font-size:12px;font-weight:600;color:var(--ink);background:#f8fafc;border:1px solid var(--line);padding:8px 12px;border-radius:8px}
  .app-bar a.active{background:var(--brand);border-color:var(--brand);color:#fff}
  .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin-top:14px}
  .kpi{background:#f8fafc;border:1px solid var(--line);border-top:3px solid var(--brand);border-radius:8px;padding:12px}
  .kpi .lbl{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.03em}
  .kpi .val{font-size:20px;font-weight:800;margin-top:4px}
  table{width:100%;border-collapse:collapse;font-size:13px}
  th{background:#f1f5f9;color:#1e293b;text-align:left;padding:9px 10px;border-bottom:2px solid #cbd5e1;font-size:12px}
  td{padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
  .badge{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px}
  .ok{background:#dcfce7;color:#166534}.warn{background:#fef3c7;color:#92400e}.bad{background:#fee2e2;color:#991b1b}.info{background:#dbeafe;color:#1e40af}
  .alert{border-radius:8px;padding:10px 14px;font-size:13px;margin-top:12px}
  .alert.warn{background:#fffbeb;border:1px solid #fcd34d;color:#92400e}
  .alert.info{background:#eff6ff;border:1px solid #bfdbfe;color:#1e40af}
  .grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:14px}
  code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}
  code{background:#f1f5f9;padding:2px 6px;border-radius:4px;font-size:12px}
  pre{background:#0f172a;color:#e2e8f0;padding:13px;border-radius:8px;overflow:auto;font-size:12px;line-height:1.45;margin:8px 0 0}
  .btn{background:var(--brand);color:#fff;border:none;border-radius:8px;padding:9px 14px;font-weight:600;font-size:13px;cursor:pointer}
  .btn.sec{background:#e2e8f0;color:#0f172a}
  .btn.danger{background:#fee2e2;color:#991b1b;padding:5px 10px;font-size:12px}
  input,select,textarea{width:100%;padding:8px 10px;border:1px solid #cbd5e1;border-radius:8px;font-size:13px;font-family:inherit;background:#fff}
  label{display:block;font-size:12px;font-weight:600;color:var(--muted);margin-bottom:4px}
  .hidden{display:none}
  .secret-box{background:#ecfdf5;border:1px solid #6ee7b7;border-radius:8px;padding:12px;margin-top:12px}
  .bar-track{background:#e2e8f0;border-radius:99px;height:10px;overflow:hidden;margin-top:6px}
  .bar-fill{height:100%;border-radius:99px;background:var(--brand)}
  .scale{display:flex;gap:4px;margin-top:14px}
  .step{flex:1;text-align:center;font-size:11px;padding:7px 0;border-radius:5px;background:#e2e8f0;color:#334155}
  .step.on{color:#fff;font-weight:800}
  .id-card{border:1px solid #cbd5e1;border-radius:12px;padding:16px;background:#fff;position:relative;overflow:hidden}
  .id-card.pan{border-top:5px solid #1d4ed8;background:linear-gradient(135deg,#f8fbff 0%,#eff6ff 100%)}
  .id-card.aadhaar{border-top:5px solid #f59e0b;background:linear-gradient(135deg,#fffdf8 0%,#fef3c7 28%,#ffffff 100%)}
  .id-card.other{border-top:5px solid #0f766e}
  .id-card.bad{border-top:5px solid #dc2626;background:#fef2f2}
  .watermark{font-size:10px;font-weight:800;letter-spacing:.08em;color:#64748b;border:1px dashed #94a3b8;padding:2px 6px;border-radius:4px;display:inline-block}
  .kv{display:grid;grid-template-columns:130px 1fr;gap:4px 10px;font-size:12.5px;margin-top:10px}
  .kv .k{color:#64748b;font-weight:600}
  .kv .v{color:#0f172a;font-weight:500;word-break:break-word}
  .alert.bad{background:#fef2f2;border:1px solid #fecaca;color:#991b1b}
  .crit{background:#7f1d1d;color:#fff}
  tr.row-anom{background:#fef2f2}
  tr.row-flag{background:#fffbeb}
  .filter-bar{display:grid;grid-template-columns:150px 150px 210px 1fr auto;gap:10px;align-items:end;margin-bottom:12px}
  @media(max-width:900px){.filter-bar{grid-template-columns:1fr 1fr}}
  .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
  .credit{color:#15803d;font-weight:700}
  .debit{color:#b91c1c;font-weight:700}
  .mini-bars{display:flex;flex-direction:column;gap:3px;min-width:130px}
  .mbar{height:7px;border-radius:99px}
  .mbar.cr{background:#16a34a}
  .mbar.dr{background:#dc2626}
  .tbl-wrap{overflow-x:auto}
</style>
</head>
<body>
<div class="mock-banner">
  <div><span class="mock-tag">LOCAL MOCK SANDBOX</span> <span id="portal-origin">127.0.0.1:{{ portal.port }}</span> &middot; Team Error 404 Synthetic Dataset &middot; Not an official government or bureau website</div>
  <div class="portal-switcher">
    {% for p in all_portals %}
      <a href="http://127.0.0.1:{{ p.port }}/" data-portal-id="{{ p.id }}" data-port="{{ p.port }}" data-short="{{ p.short }}" class="{{ 'curr' if p.id == portal.id else '' }}">{{ p.short }} :{{ p.port }}</a>
    {% endfor %}
  </div>
</div>

<header>
  <div class="head-inner">
    <div class="brand-row">
      <div class="brand-badge">{{ portal.code }}</div>
      <div>
        <h1>{{ portal.name }} <span style="font-size:13px;font-weight:500;opacity:.85">(Mock)</span></h1>
        <p>{{ subtitle }} &middot; <a class="docs-link" href="docs" target="_blank">Swagger /docs</a></p>
      </div>
    </div>
    <div class="tabs">
      <button class="tab-btn active" data-tab="view" onclick="switchTab('view')">Dashboard</button>
      <button class="tab-btn" data-tab="keys" onclick="switchTab('keys')">API Keys</button>
      <button class="tab-btn" data-tab="play" onclick="switchTab('play')">API Playground</button>
    </div>
  </div>
</header>

<main>
  <section id="tab-view">
    <div class="card">
      <div style="font-size:11px;font-weight:700;color:var(--muted);margin-bottom:8px;text-transform:uppercase">Team Error 404 Demo Applicants</div>
      <div class="app-bar">
        {% for a in applicants %}
          <a href="{{ a.href }}" class="{{ 'active' if a.pan == selected.pan else '' }}">{{ a.name }} &middot; {{ a.business }} (<code>{{ a.pan }}</code>)</a>
        {% endfor %}
      </div>
    </div>
    {{ body_html|safe }}
  </section>

  <section id="tab-keys" class="hidden">
    <div class="card">
      <h2 style="margin-top:0">Generate Local X-API-Key</h2>
      <p style="font-size:13px;color:var(--muted);margin-top:-6px">Keys are stored as SHA-256 hashes inside <code>shared/mock_portals.db</code>. Raw keys appear once on creation and work across your LangGraph / Python agents.</p>
      <div class="grid2">
        <div>
          <label for="key-label">Key Label</label>
          <input id="key-label" value="Agent 1 — Intake & Verification">
        </div>
        <div>
          <label for="key-scope">Access Scope</label>
          <select id="key-scope">
            <option value="all">all (ports 8101–8107)</option>
            {% for p in all_portals %}
              <option value="{{ p.id }}" {{ 'selected' if p.id == portal.id else '' }}>{{ p.id }} ({{ p.name }})</option>
            {% endfor %}
          </select>
        </div>
      </div>
      <div style="margin-top:12px">
        <button class="btn" onclick="generateKey()">Create API Key</button>
      </div>
      <div id="new-key-box" class="secret-box hidden">
        <div style="font-size:12px;font-weight:700;color:#065f46">Copy this key now — it will not be shown again:</div>
        <div style="display:flex;gap:8px;align-items:center;margin-top:8px;flex-wrap:wrap">
          <code id="new-key-value" style="font-size:13px;background:#fff;border:1px solid #6ee7b7;padding:6px 10px"></code>
          <button class="btn sec" onclick="copyText(document.getElementById('new-key-value').textContent, this)">Copy</button>
          <button class="btn sec" onclick="useInPlayground()">Test in Playground</button>
        </div>
      </div>
      <div id="key-error" style="color:#b91c1c;font-size:12px;margin-top:8px"></div>
    </div>

    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <h3 style="margin:0">Active &amp; Revoked Keys</h3>
        <button class="btn sec" onclick="loadKeys()">Refresh</button>
      </div>
      <table>
        <thead><tr><th>Key ID</th><th>Label</th><th>Scope</th><th>Prefix</th><th>Status</th><th>Last Used</th><th>Action</th></tr></thead>
        <tbody id="keys-tbody"></tbody>
      </table>
      <p style="font-size:11px;color:var(--muted);margin:10px 0 0">Pre-seeded starter key: <code>{{ starter_key }}</code> (scope: <code>all</code>). Revoke above anytime.</p>
    </div>
  </section>

  <section id="tab-play" class="hidden">
    <div class="card">
      <h2 style="margin-top:0">Interactive API Playground</h2>
      <div class="grid2">
        <div>
          <label for="pg-endpoint">Endpoint</label>
          <select id="pg-endpoint" onchange="syncPg()"></select>
        </div>
        <div>
          <label for="pg-key">X-API-Key Header</label>
          <input id="pg-key" value="{{ starter_key }}">
        </div>
      </div>
      <div id="pg-body-wrap" class="hidden" style="margin-top:12px">
        <label for="pg-body">JSON Request Body</label>
        <textarea id="pg-body" rows="4" style="font-family:ui-monospace,monospace;font-size:12px"></textarea>
      </div>
      <div style="margin-top:12px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">
        <button class="btn" onclick="sendPg()">Send Request</button>
        <span id="pg-status" style="font-size:12px;font-weight:700"></span>
      </div>
      <pre id="pg-output">// Click "Send Request" to inspect the live JSON response.</pre>
    </div>
    <div class="card">
      <h3 style="margin-top:0">Code Snippets</h3>
      <div style="font-size:12px;font-weight:700;color:var(--muted)">cURL</div>
      <pre id="pg-curl"></pre>
      <div style="font-size:12px;font-weight:700;color:var(--muted);margin-top:12px">Python (httpx)</div>
      <pre id="pg-python"></pre>
    </div>
  </section>
</main>

<script>
const ENDPOINTS = {{ endpoints_json|safe }};
const PORTAL_ID = "{{ portal.id }}";
const APP_BASE = window.location.pathname.endsWith('/') ? window.location.pathname : window.location.pathname + '/';
function appUrl(path){ return APP_BASE + String(path).replace(/^\/+/, ''); }
const pathSegments = window.location.pathname.split('/').filter(Boolean);
const portalSegmentIndex = pathSegments.indexOf(PORTAL_ID);
const isGatewayMounted = portalSegmentIndex >= 0;
const gatewayBase = isGatewayMounted && portalSegmentIndex > 0
  ? '/' + pathSegments.slice(0, portalSegmentIndex).join('/')
  : '';
if(isGatewayMounted) document.getElementById('portal-origin').textContent = 'Hosted gateway';
document.querySelectorAll('.portal-switcher a').forEach(link=>{
  const suffix = isGatewayMounted ? `/${link.dataset.portalId}/` : `http://127.0.0.1:${link.dataset.port}/`;
  link.href = isGatewayMounted ? gatewayBase + suffix : suffix;
  link.textContent = link.dataset.short + (isGatewayMounted ? '' : ' :' + link.dataset.port);
});
function switchTab(name){
  ['view','keys','play'].forEach(t=>{
    document.getElementById('tab-'+t).classList.toggle('hidden', t!==name);
    document.querySelector('[data-tab="'+t+'"]').classList.toggle('active', t===name);
  });
  if(name==='keys') loadKeys();
  if(name==='play') updateSnippets();
}
function copyText(txt, btn){
  if(navigator.clipboard) navigator.clipboard.writeText(txt);
  const old = btn.textContent;
  btn.textContent = 'Copied!';
  setTimeout(()=>{ btn.textContent = old; }, 1200);
}
function useInPlayground(){
  document.getElementById('pg-key').value = document.getElementById('new-key-value').textContent;
  switchTab('play');
}
async function generateKey(){
  document.getElementById('key-error').textContent = '';
  const label = document.getElementById('key-label').value.trim();
  const scope = document.getElementById('key-scope').value;
  try{
    const res = await fetch(appUrl('ui/keys'), {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({label, scope})});
    const data = await res.json();
    if(!res.ok) throw new Error(data.detail || 'Failed to create key');
    document.getElementById('new-key-value').textContent = data.api_key;
    document.getElementById('new-key-box').classList.remove('hidden');
    loadKeys();
  }catch(e){
    document.getElementById('key-error').textContent = e.message;
  }
}
async function revokeKey(id){
  await fetch(appUrl('ui/keys/' + encodeURIComponent(id)), {method:'DELETE'});
  loadKeys();
}
function cell(text, mono){
  const td = document.createElement('td');
  if(mono){ const c = document.createElement('code'); c.textContent = text; td.appendChild(c); }
  else td.textContent = text;
  return td;
}
async function loadKeys(){
  const tb = document.getElementById('keys-tbody');
  tb.replaceChildren();
  const res = await fetch(appUrl('ui/keys'));
  const data = await res.json();
  data.keys.forEach(k=>{
    const tr = document.createElement('tr');
    tr.appendChild(cell(k.key_id, true));
    tr.appendChild(cell(k.label, false));
    tr.appendChild(cell(k.scope, true));
    tr.appendChild(cell(k.key_prefix, true));
    const st = document.createElement('td');
    const b = document.createElement('span');
    b.className = 'badge ' + (k.is_active ? 'ok' : 'bad');
    b.textContent = k.is_active ? 'ACTIVE' : 'REVOKED';
    st.appendChild(b);
    tr.appendChild(st);
    tr.appendChild(cell(k.last_used_at || 'never', false));
    const act = document.createElement('td');
    if(k.is_active){
      const btn = document.createElement('button');
      btn.className = 'btn danger';
      btn.textContent = 'Revoke';
      btn.onclick = () => revokeKey(k.key_id);
      act.appendChild(btn);
    } else act.textContent = '-';
    tr.appendChild(act);
    tb.appendChild(tr);
  });
}
function initPg(){
  const sel = document.getElementById('pg-endpoint');
  ENDPOINTS.forEach((ep, i)=>{
    const o = document.createElement('option');
    o.value = i;
    o.textContent = ep.method + ' ' + ep.path + ' — ' + ep.desc;
    sel.appendChild(o);
  });
  syncPg();
}
function syncPg(){
  const ep = ENDPOINTS[Number(document.getElementById('pg-endpoint').value)];
  const w = document.getElementById('pg-body-wrap');
  if(ep.method === 'POST'){
    w.classList.remove('hidden');
    document.getElementById('pg-body').value = JSON.stringify(ep.sample_body || {}, null, 2);
  } else w.classList.add('hidden');
  updateSnippets();
}
function updateSnippets(){
  const ep = ENDPOINTS[Number(document.getElementById('pg-endpoint').value)];
  const key = document.getElementById('pg-key').value || 'YOUR_API_KEY';
  const url = window.location.origin + appUrl(ep.path);
  if(ep.method === 'POST'){
    const body = document.getElementById('pg-body').value.replace(/'/g, "");
    document.getElementById('pg-curl').textContent = `curl -X POST "${url}" -H "X-API-Key: ${key}" -H "Content-Type: application/json" -d '${body}'`;
    document.getElementById('pg-python').textContent = `import httpx\nr = httpx.post("${url}", headers={"X-API-Key": "${key}"}, json=${JSON.stringify(ep.sample_body || {})})\nprint(r.status_code, r.json())`;
  } else {
    document.getElementById('pg-curl').textContent = `curl "${url}" -H "X-API-Key: ${key}"`;
    document.getElementById('pg-python').textContent = `import httpx\nr = httpx.get("${url}", headers={"X-API-Key": "${key}"})\nprint(r.status_code, r.json())`;
  }
}
async function sendPg(){
  const ep = ENDPOINTS[Number(document.getElementById('pg-endpoint').value)];
  const key = document.getElementById('pg-key').value.trim();
  const st = document.getElementById('pg-status');
  const out = document.getElementById('pg-output');
  const opts = {method: ep.method, headers: {}};
  if(key) opts.headers['X-API-Key'] = key;
  if(ep.method === 'POST'){
    opts.headers['Content-Type'] = 'application/json';
    opts.body = document.getElementById('pg-body').value;
  }
  updateSnippets();
  try{
    const res = await fetch(appUrl(ep.path), opts);
    const txt = await res.text();
    st.textContent = 'HTTP ' + res.status;
    st.style.color = res.ok ? '#166534' : '#b91c1c';
    try{ out.textContent = JSON.stringify(JSON.parse(txt), null, 2); } catch(_){ out.textContent = txt; }
  }catch(e){
    st.textContent = 'ERROR';
    st.style.color = '#b91c1c';
    out.textContent = e.message;
  }
}
document.getElementById('pg-key').addEventListener('input', updateSnippets);
document.getElementById('pg-body').addEventListener('input', updateSnippets);
initPg();
</script>
</body></html>""")

def render_shell(portal_id: str, subtitle: str, applicants: list[dict], selected: dict, body_html: str, endpoints: list[dict]) -> str:
    portal = next(p for p in PORTAL_REGISTRY if p["id"] == portal_id)
    app_links = [{**a, "href": f"?pan={a['pan']}"} for a in applicants]
    return SHELL_TEMPLATE.render(
        portal=portal,
        all_portals=PORTAL_REGISTRY,
        subtitle=subtitle,
        applicants=app_links,
        selected=selected,
        body_html=body_html,
        endpoints_json=json.dumps(endpoints),
        starter_key=STARTER_DEV_KEY,
    )
