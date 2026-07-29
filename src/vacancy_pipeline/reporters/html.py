import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)

BASE = Path(__file__).resolve().parents[3]  # project root


def _load_submissions() -> dict:
    path = BASE / "data" / "submissions.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _load_edits() -> dict:
    edits_dir = BASE / "data" / "cover_letter_edits"
    edits: dict = {}
    if not edits_dir.exists():
        return edits
    for f in edits_dir.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            edits[f.stem] = data["text"]
        except Exception:
            pass
    return edits


def generate(records: List[dict], output_path: Path) -> None:
    edits = _load_edits()
    merged = []
    for r in records:
        com_safe = (r.get("com_number") or "").replace("/", "_")
        if com_safe in edits:
            r = dict(r)
            r["cover_letter"] = edits[com_safe]
        merged.append(r)
    records = merged

    n = len(records)
    json_blob = json.dumps(records, ensure_ascii=False)
    submissions_blob = json.dumps(_load_submissions(), ensure_ascii=False)
    date_str = datetime.now().strftime("%d %B %Y")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>EU Vacancy Dashboard</title>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}

body{{
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  font-size:14px;
  background:#f5f6fa;
  color:#1a1a2e;
  min-height:100vh;
}}

/* ── Header ── */
header{{
  background:#003399;
  color:#fff;
  padding:18px 32px;
  display:flex;
  align-items:center;
  gap:16px;
}}
header .eu-flag{{font-size:28px;letter-spacing:-2px}}
header h1{{font-size:18px;font-weight:600}}
header p{{font-size:12px;opacity:.75;margin-top:3px}}

/* ── Stats bar ── */
.stats-bar{{
  background:#fff;
  border-bottom:1px solid #e2e6ea;
  padding:12px 32px;
  display:flex;
  gap:28px;
  align-items:center;
  flex-wrap:wrap;
}}
.stat{{display:flex;align-items:center;gap:8px}}
.dot{{width:10px;height:10px;border-radius:50%}}
.dot-all{{background:#003399}}
.dot-apply{{background:#2ecc71}}
.dot-active{{background:#f39c12}}
.dot-skip{{background:#bdc3cc}}
.dot-submitted{{background:#8b5cf6}}
.stat strong{{font-size:20px;font-weight:700}}
.stat span{{font-size:13px;color:#555}}

/* ── Controls ── */
.controls{{
  padding:14px 32px;
  display:flex;
  gap:12px;
  flex-wrap:wrap;
  align-items:flex-end;
}}
.filter-group{{display:flex;flex-direction:column;gap:4px}}
.filter-group label{{font-size:11px;font-weight:600;color:#666;text-transform:uppercase;letter-spacing:.04em}}
.controls input,.controls select{{
  height:36px;
  border:1px solid #ccd0d8;
  border-radius:6px;
  padding:0 11px;
  font-size:13px;
  background:#fff;
  color:#1a1a2e;
  outline:none;
  transition:border-color .15s;
}}
.controls input{{width:260px}}
.controls input:focus,.controls select:focus{{border-color:#003399}}
.reset-btn{{
  height:36px;
  padding:0 14px;
  border:1px solid #ccd0d8;
  border-radius:6px;
  background:#fff;
  font-size:13px;
  cursor:pointer;
  color:#555;
  margin-top:20px;
}}
.reset-btn:hover{{background:#f0f2f5}}

.count-label{{padding:0 32px 8px;font-size:12px;color:#888}}

/* ── Table ── */
.table-wrap{{padding:0 32px 40px;overflow-x:auto}}
table{{
  width:100%;
  border-collapse:collapse;
  background:#fff;
  border-radius:10px;
  overflow:hidden;
  box-shadow:0 1px 4px rgba(0,0,0,.08);
}}
thead th{{
  background:#003399;
  color:#fff;
  padding:11px 12px;
  text-align:left;
  font-size:11px;
  font-weight:600;
  text-transform:uppercase;
  letter-spacing:.04em;
  white-space:nowrap;
  cursor:pointer;
  user-select:none;
}}
thead th:hover{{background:#0040b8}}
thead th .sa{{margin-left:4px;opacity:.5}}
thead th.sorted-asc  .sa::after{{content:"▲";opacity:1}}
thead th.sorted-desc .sa::after{{content:"▼";opacity:1}}
thead th:not(.sorted-asc):not(.sorted-desc) .sa::after{{content:"⇅"}}
thead th.no-sort{{cursor:default}}
thead th.no-sort:hover{{background:#003399}}

tbody tr{{border-bottom:1px solid #eef0f4;transition:background .1s}}
tbody tr:last-child{{border-bottom:none}}
tbody tr:hover{{background:#f4f7ff}}
td{{padding:10px 12px;vertical-align:middle}}

/* ── Badges ── */
.badge{{
  display:inline-block;
  padding:2px 9px;
  border-radius:20px;
  font-size:11px;
  font-weight:700;
  text-transform:uppercase;
  letter-spacing:.03em;
  white-space:nowrap;
}}
.badge-apply  {{background:#d4f5e2;color:#1a7a45}}
.badge-noapply{{background:#ffe3e3;color:#b91c1c}}
.badge-skip   {{background:#fff3e3;color:#a05000}}
.badge-expired{{background:#edeef0;color:#777}}
.badge-error  {{background:#f3e8ff;color:#6b21a8}}

.status-dot{{
  display:inline-block;
  width:7px;height:7px;
  border-radius:50%;
  margin-right:5px;
  vertical-align:middle;
}}
.status-dot-active{{background:#2ecc71}}
.status-dot-closed{{background:#bdc3cc}}

/* ── Score pill ── */
.score-pill{{
  display:inline-block;
  padding:3px 10px;
  border-radius:16px;
  font-weight:700;
  font-size:12px;
  min-width:36px;
  text-align:center;
}}
.score-high{{background:#d4f5e2;color:#1a7a45}}
.score-mid {{background:#fff3cd;color:#856404}}
.score-low {{background:#ffe3e3;color:#b91c1c}}
.score-none{{background:#edeef0;color:#888}}

/* ── Table cells ── */
.com-num{{font-weight:600;color:#003399;font-size:12px;white-space:nowrap}}
.title-cell{{max-width:300px;line-height:1.4;font-weight:500}}
.unit-cell{{font-size:11px;color:#666;margin-top:2px;line-height:1.35}}
.grade-cell{{font-size:12px;white-space:nowrap;color:#444}}
.date-cell{{white-space:nowrap;font-size:12px}}
.contact-cell{{font-size:12px}}
.contact-cell a{{color:#003399;text-decoration:none}}
.contact-cell a:hover{{text-decoration:underline}}

.view-btn{{
  padding:4px 12px;
  border:1px solid #c8d3f0;
  border-radius:6px;
  background:#f0f4ff;
  color:#003399;
  font-size:12px;
  font-weight:500;
  cursor:pointer;
  white-space:nowrap;
}}
.view-btn:hover{{background:#d8e2ff}}

.cover-letter-btn{{
  padding:4px 12px;
  border:1px solid #a8dbb8;
  border-radius:6px;
  background:#edfaf3;
  color:#1a7a45;
  font-size:12px;
  font-weight:500;
  cursor:pointer;
  white-space:nowrap;
  margin-left:6px;
}}
.cover-letter-btn:hover{{background:#d4f5e2}}

.action-cell{{display:flex;align-items:center;gap:0}}

.cover-letter-editor{{
  font-family:Georgia,serif;
  font-size:13px;
  line-height:1.7;
  background:#fafbfc;
  border:1px solid #eef0f4;
  border-radius:6px;
  padding:16px;
  min-height:360px;
  width:100%;
  resize:vertical;
  color:#333;
  margin-top:8px;
  outline:none;
  box-sizing:border-box;
}}
.cover-letter-editor:focus{{border-color:#003399}}

.cl-actions{{
  display:flex;
  align-items:center;
  gap:10px;
  margin-top:10px;
  flex-wrap:wrap;
}}
.save-btn{{
  padding:5px 16px;
  border:1px solid #a8dbb8;
  border-radius:6px;
  background:#edfaf3;
  color:#1a7a45;
  font-size:12px;
  font-weight:600;
  cursor:pointer;
}}
.save-btn:hover{{background:#d4f5e2}}
.pdf-btn{{
  padding:5px 16px;
  border:1px solid #c8d3f0;
  border-radius:6px;
  background:#f0f4ff;
  color:#003399;
  font-size:12px;
  font-weight:600;
  cursor:pointer;
}}
.pdf-btn:hover{{background:#d8e2ff}}
.cl-status{{
  font-size:11px;
  color:#888;
  font-style:italic;
}}

.submitted-chip{{
  display:inline-block;
  padding:2px 8px;
  border-radius:20px;
  font-size:10px;
  font-weight:700;
  background:#ede9fe;
  color:#6d28d9;
  white-space:nowrap;
  margin-left:6px;
}}
.submit-btn{{
  padding:5px 14px;
  border:1px solid #c4b5fd;
  border-radius:6px;
  background:#ede9fe;
  color:#6d28d9;
  font-size:12px;
  font-weight:600;
  cursor:pointer;
}}
.submit-btn:hover{{background:#ddd6fe}}
.submit-btn.submitted{{
  background:#f3f4f6;
  border-color:#d1d5db;
  color:#6b7280;
}}
.submit-btn.submitted:hover{{background:#e5e7eb}}

.cl-path-row{{
  display:flex;
  align-items:center;
  gap:8px;
  margin-bottom:8px;
  flex-wrap:wrap;
}}
.cl-path{{
  font-family:monospace;
  font-size:11px;
  color:#555;
  background:#f0f2f5;
  border:1px solid #dde1e8;
  border-radius:4px;
  padding:3px 8px;
  flex:1;
  min-width:0;
  overflow:hidden;
  text-overflow:ellipsis;
  white-space:nowrap;
}}
.copy-path-btn{{
  padding:3px 10px;
  border:1px solid #c8d3f0;
  border-radius:5px;
  background:#f0f4ff;
  color:#003399;
  font-size:11px;
  font-weight:500;
  cursor:pointer;
  white-space:nowrap;
  flex-shrink:0;
}}
.copy-path-btn:hover{{background:#d8e2ff}}

.no-results{{
  text-align:center;
  padding:48px;
  color:#aaa;
  font-size:15px;
  display:none;
}}

/* ── Modal ── */
.modal-overlay{{
  display:none;
  position:fixed;
  inset:0;
  background:rgba(0,0,0,.45);
  z-index:200;
  align-items:center;
  justify-content:center;
  padding:20px;
}}
.modal-overlay.open{{display:flex}}

.modal{{
  background:#fff;
  border-radius:12px;
  width:100%;
  max-width:1020px;
  max-height:88vh;
  overflow-y:auto;
  box-shadow:0 24px 80px rgba(0,0,0,.25);
  display:flex;
  flex-direction:column;
}}

.modal-header{{
  background:#003399;
  color:#fff;
  padding:20px 24px 16px;
  border-radius:12px 12px 0 0;
  position:sticky;
  top:0;
  z-index:10;
}}
.modal-header-top{{
  display:flex;
  align-items:flex-start;
  justify-content:space-between;
  gap:12px;
}}
.modal-com{{font-size:12px;opacity:.75;margin-bottom:4px}}
.modal-title{{font-size:16px;font-weight:700;line-height:1.3}}
.modal-unit{{font-size:12px;opacity:.8;margin-top:4px}}

.modal-score-block{{text-align:center;flex-shrink:0}}
.modal-score-num{{font-size:32px;font-weight:800;line-height:1}}
.modal-score-label{{font-size:10px;opacity:.7;text-transform:uppercase;letter-spacing:.06em}}
.score-bar-wrap{{
  width:60px;
  height:4px;
  background:rgba(255,255,255,.3);
  border-radius:2px;
  margin-top:5px;
}}
.score-bar{{height:4px;border-radius:2px;background:#fff}}

.modal-close{{
  background:none;
  border:none;
  color:#fff;
  font-size:22px;
  cursor:pointer;
  line-height:1;
  opacity:.8;
  flex-shrink:0;
  padding:0 4px;
}}
.modal-close:hover{{opacity:1}}

.modal-body{{
  display:grid;
  grid-template-columns:220px 1fr;
  gap:0;
}}
@media(max-width:580px){{
  .modal-body{{grid-template-columns:1fr}}
}}

.modal-meta{{
  padding:20px;
  border-right:1px solid #eef0f4;
  background:#fafbfc;
}}
.modal-meta h3{{
  font-size:11px;
  font-weight:700;
  text-transform:uppercase;
  letter-spacing:.06em;
  color:#888;
  margin-bottom:12px;
}}
.meta-row{{
  display:flex;
  flex-direction:column;
  margin-bottom:12px;
}}
.meta-label{{font-size:11px;color:#888;margin-bottom:2px}}
.meta-value{{font-size:13px;color:#1a1a2e;font-weight:500}}
.meta-value a{{color:#003399;text-decoration:none}}
.meta-value a:hover{{text-decoration:underline}}

.modal-assessment{{padding:20px}}
.assessment-section{{margin-bottom:20px}}
.assessment-section:last-child{{margin-bottom:0}}
.assessment-section h3{{
  font-size:12px;
  font-weight:700;
  text-transform:uppercase;
  letter-spacing:.06em;
  color:#003399;
  margin-bottom:8px;
  padding-bottom:5px;
  border-bottom:1px solid #eef0f4;
}}
.assessment-section p{{font-size:13px;line-height:1.6;color:#333}}
.assessment-section ul{{list-style:none;padding:0}}
.assessment-section ul li{{
  font-size:13px;
  line-height:1.5;
  padding:4px 0 4px 18px;
  position:relative;
  color:#333;
}}
.assessment-section ul li::before{{
  content:"";
  position:absolute;
  left:4px;top:11px;
  width:6px;height:6px;
  border-radius:50%;
}}
.strengths-list li::before{{background:#2ecc71}}
.gaps-list li::before{{background:#e74c3c}}
.keywords-wrap{{display:flex;flex-wrap:wrap;gap:6px}}
.keyword-chip{{
  display:inline-block;
  padding:3px 10px;
  background:#eef4ff;
  color:#003399;
  border-radius:20px;
  font-size:11px;
  font-weight:500;
}}
.no-items{{font-size:13px;color:#aaa;font-style:italic}}
</style>
</head>
<body>

<header>
  <div class="eu-flag">🇪🇺</div>
  <div>
    <h1>European Commission — Job Match Dashboard</h1>
    <p>Generated {date_str} &mdash; {n} notices</p>
  </div>
</header>

<div class="stats-bar">
  <div class="stat"><div class="dot dot-all"></div><strong id="stat-total">—</strong><span>Total</span></div>
  <div class="stat"><div class="dot dot-apply"></div><strong id="stat-apply">—</strong><span>Apply</span></div>
  <div class="stat"><div class="dot dot-active"></div><strong id="stat-active">—</strong><span>Active</span></div>
  <div class="stat"><div class="dot dot-skip"></div><strong id="stat-skip">—</strong><span>Expired</span></div>
  <div class="stat"><div class="dot dot-submitted"></div><strong id="stat-submitted">—</strong><span>Submitted</span></div>
</div>

<div class="controls">
  <div class="filter-group">
    <label>Search</label>
    <input id="search" placeholder="Title, unit, COM number, reasoning…">
  </div>
  <div class="filter-group">
    <label>Decision</label>
    <select id="filter-decision">
      <option value="">All decisions</option>
      <option value="APPLY">Apply</option>
      <option value="NO_APPLY">No apply</option>
      <option value="SKIP">Skip</option>
      <option value="SKIPPED_EXPIRED">Expired</option>
    </select>
  </div>
  <div class="filter-group">
    <label>Status</label>
    <select id="filter-status">
      <option value="">All statuses</option>
      <option value="active">Active</option>
      <option value="closed">Closed</option>
    </select>
  </div>
  <div class="filter-group">
    <label>Location</label>
    <select id="filter-location"><option value="">All locations</option></select>
  </div>
  <div class="filter-group">
    <label>Budget</label>
    <select id="filter-budget"><option value="">All budgets</option></select>
  </div>
  <button class="reset-btn" onclick="resetFilters()">Reset</button>
</div>

<div class="count-label" id="count-label"></div>

<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th onclick="sortBy('decision')" data-key="decision">Decision<span class="sa"></span></th>
        <th onclick="sortBy('score')" data-key="score">Score<span class="sa"></span></th>
        <th onclick="sortBy('com_number')" data-key="com_number">COM<span class="sa"></span></th>
        <th onclick="sortBy('title')" data-key="title">Title / Unit<span class="sa"></span></th>
        <th onclick="sortBy('grade')" data-key="grade">Grade<span class="sa"></span></th>
        <th onclick="sortBy('location')" data-key="location">Location<span class="sa"></span></th>
        <th onclick="sortBy('closing_date')" data-key="closing_date">Closing<span class="sa"></span></th>
        <th class="no-sort">Contact</th>
        <th class="no-sort"></th>
      </tr>
    </thead>
    <tbody id="tbody"></tbody>
  </table>
  <div class="no-results" id="no-results">No vacancies match your filters.</div>
</div>

<!-- Detail modal -->
<div class="modal-overlay" id="modal-overlay" onclick="closeModal(event)">
  <div class="modal" id="modal">
    <div class="modal-header">
      <div class="modal-header-top">
        <div style="flex:1;min-width:0">
          <div class="modal-com" id="m-com"></div>
          <div class="modal-title" id="m-title"></div>
          <div class="modal-unit" id="m-unit"></div>
        </div>
        <div class="modal-score-block">
          <div class="modal-score-num" id="m-score-num"></div>
          <div class="modal-score-label">Score</div>
          <div class="score-bar-wrap"><div class="score-bar" id="m-score-bar"></div></div>
        </div>
        <div style="display:flex;flex-direction:column;align-items:flex-end;gap:8px;flex-shrink:0">
          <button class="modal-close" onclick="closeModalDirect()">×</button>
          <span id="m-badge"></span>
        </div>
      </div>
    </div>
    <div class="modal-body">
      <div class="modal-meta">
        <h3>Job Details</h3>
        <div class="meta-row"><span class="meta-label">Grade</span><span class="meta-value" id="m-grade"></span></div>
        <div class="meta-row"><span class="meta-label">Location</span><span class="meta-value" id="m-location"></span></div>
        <div class="meta-row"><span class="meta-label">Budget</span><span class="meta-value" id="m-budget"></span></div>
        <div class="meta-row"><span class="meta-label">Management</span><span class="meta-value" id="m-mgmt"></span></div>
        <div class="meta-row"><span class="meta-label">Published</span><span class="meta-value" id="m-pub"></span></div>
        <div class="meta-row"><span class="meta-label">Closing</span><span class="meta-value" id="m-closing"></span></div>
        <div class="meta-row"><span class="meta-label">Job ID</span><span class="meta-value" id="m-jobid"></span></div>
        <div class="meta-row"><span class="meta-label">Notice</span><span class="meta-value" id="m-pdf"></span></div>
        <div class="meta-row"><span class="meta-label">Contact</span><span class="meta-value" id="m-contact"></span></div>
        <div class="meta-row">
          <span class="meta-label">Submitted</span>
          <span class="meta-value" id="m-submitted-date" style="font-size:12px;color:#6d28d9;margin-bottom:6px"></span>
          <button class="submit-btn" id="m-submit-btn" onclick="markSubmitted()"></button>
        </div>
      </div>
      <div class="modal-assessment">
        <div class="assessment-section">
          <h3>Reasoning</h3>
          <p id="m-reasoning"></p>
        </div>
        <div class="assessment-section">
          <h3>Strengths</h3>
          <ul class="strengths-list" id="m-strengths"></ul>
        </div>
        <div class="assessment-section">
          <h3>Gaps</h3>
          <ul class="gaps-list" id="m-gaps"></ul>
        </div>
        <div class="assessment-section">
          <h3>Missing Keywords</h3>
          <div class="keywords-wrap" id="m-keywords"></div>
        </div>
        <div class="assessment-section" id="m-cl-section" style="display:none">
          <h3>Cover Letter</h3>
          <div class="cl-path-row">
            <span class="cl-path" id="m-cl-path"></span>
            <button class="copy-path-btn" id="m-copy-btn" onclick="copyPath()">Copy path</button>
          </div>
          <textarea class="cover-letter-editor" id="m-cl-editor" spellcheck="false"></textarea>
          <div class="cl-actions">
            <button class="save-btn" onclick="saveCoverLetter()">Save</button>
            <button class="pdf-btn" onclick="generatePDF()">Generate PDF</button>
            <span class="cl-status" id="m-cl-status"></span>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
const RAW = {json_blob};
const SUBMISSIONS = {submissions_blob};

function parseDate(s) {{
  if (!s) return null;
  const [y, m, d] = s.split('/');
  return new Date(+y, +m - 1, +d);
}}

const TODAY = new Date(); TODAY.setHours(0,0,0,0);

const DATA = RAW.map(r => ({{
  ...r,
  status: (parseDate(r.closing_date) >= TODAY) ? 'active' : 'closed',
  _closing: parseDate(r.closing_date),
  _pubFrom: parseDate(r.pub_from),
}}));

function populateSelect(id, key) {{
  const sel = document.getElementById(id);
  [...new Set(DATA.map(r => r[key]).filter(Boolean))].sort()
    .forEach(v => {{ const o = document.createElement('option'); o.value = o.textContent = v; sel.appendChild(o); }});
}}
populateSelect('filter-location', 'location');
populateSelect('filter-budget', 'budget');

function comSafe(com) {{ return (com || '').replaceAll('/', '_'); }}
function fmtSubmittedDate(iso) {{
  if (!iso) return '';
  const d = new Date(iso);
  return d.toLocaleDateString('en-GB', {{day:'2-digit', month:'short', year:'numeric'}});
}}

function updateStats() {{
  document.getElementById('stat-total').textContent     = DATA.length;
  document.getElementById('stat-apply').textContent     = DATA.filter(r => r.result?.decision === 'APPLY').length;
  document.getElementById('stat-active').textContent    = DATA.filter(r => r.status === 'active').length;
  document.getElementById('stat-skip').textContent      = DATA.filter(r => r.result?.decision?.includes('SKIPPED')).length;
  document.getElementById('stat-submitted').textContent = Object.keys(SUBMISSIONS).length;
}}
updateStats();

let sortKey = 'score', sortDir = -1;

function sortBy(key) {{
  if (sortKey === key) sortDir *= -1; else {{ sortKey = key; sortDir = 1; }}
  document.querySelectorAll('thead th[data-key]').forEach(th => {{
    th.classList.remove('sorted-asc', 'sorted-desc');
    if (th.dataset.key === key) th.classList.add(sortDir === 1 ? 'sorted-asc' : 'sorted-desc');
  }});
  render();
}}

function getVal(r, key) {{
  if (key === 'closing_date') return r._closing || new Date(0);
  if (key === 'score')        return r.result?.score ?? -1;
  if (key === 'decision')     return r.result?.decision || '';
  return (r[key] || '').toLowerCase();
}}

function decisionBadge(d) {{
  const map = {{
    APPLY:           ['apply',   'Apply'],
    NO_APPLY:        ['noapply', 'No Apply'],
    SKIP:            ['skip',    'Skip'],
    SKIPPED_EXPIRED: ['expired', 'Expired'],
    ERROR:           ['error',   'Error'],
  }};
  const [cls, label] = map[d] || ['expired', d || '—'];
  return `<span class="badge badge-${{cls}}">${{label}}</span>`;
}}

function scorePill(score) {{
  if (score == null || score < 0) return `<span class="score-pill score-none">—</span>`;
  const cls = score >= 70 ? 'score-high' : score >= 50 ? 'score-mid' : 'score-low';
  return `<span class="score-pill ${{cls}}">${{score}}</span>`;
}}

function fmtContact(email) {{
  if (!email) return '—';
  return `<a href="mailto:${{email}}" title="${{email}}">${{email.split('@')[0]}}</a>`;
}}

function fmtStatus(r) {{
  const dot = r.status === 'active' ? 'active' : 'closed';
  return `<span class="status-dot status-dot-${{dot}}"></span><span class="date-cell">${{r.closing_date || '—'}}</span>`;
}}

function render() {{
  const search   = document.getElementById('search').value.toLowerCase();
  const decision = document.getElementById('filter-decision').value;
  const status   = document.getElementById('filter-status').value;
  const location = document.getElementById('filter-location').value;
  const budget   = document.getElementById('filter-budget').value;

  let filtered = DATA.filter(r => {{
    if (decision && r.result?.decision !== decision) return false;
    if (status   && r.status           !== status)   return false;
    if (location && r.location         !== location) return false;
    if (budget   && r.budget           !== budget)   return false;
    if (search) {{
      const hay = [r.title, r.unit, r.com_number, r.result?.reasoning || ''].join(' ').toLowerCase();
      if (!hay.includes(search)) return false;
    }}
    return true;
  }});

  filtered.sort((a, b) => {{
    const av = getVal(a, sortKey), bv = getVal(b, sortKey);
    if (av < bv) return -sortDir;
    if (av > bv) return  sortDir;
    return 0;
  }});

  const tbody = document.getElementById('tbody');
  tbody.innerHTML = '';
  filtered.forEach((r, i) => {{
    const clBtn = r.cover_letter_path
      ? `<button class="cover-letter-btn" onclick="openCoverLetter(${{i}},filteredData)">Cover Letter</button>`
      : '';
    const sub = SUBMISSIONS[comSafe(r.com_number)];
    const subChip = sub
      ? `<span class="submitted-chip" title="Submitted ${{fmtSubmittedDate(sub.submitted_at)}}">Submitted</span>`
      : '';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${{decisionBadge(r.result?.decision)}}${{subChip}}</td>
      <td>${{scorePill(r.result?.score)}}</td>
      <td><span class="com-num">${{r.com_number || '—'}}</span></td>
      <td class="title-cell">${{r.title}}<div class="unit-cell">${{r.unit || ''}}</div></td>
      <td class="grade-cell">${{r.grade || '—'}}</td>
      <td>${{r.location || '—'}}</td>
      <td>${{fmtStatus(r)}}</td>
      <td class="contact-cell">${{fmtContact(r.contact_email)}}</td>
      <td class="action-cell"><button class="view-btn" onclick="openModal(${{i}},filteredData)">View</button>${{clBtn}}</td>
    `;
    tbody.appendChild(tr);
  }});

  filteredData = filtered;
  document.getElementById('count-label').textContent =
    `Showing ${{filtered.length}} of ${{DATA.length}} vacancies`;
  document.getElementById('no-results').style.display = filtered.length ? 'none' : 'block';
}}

let filteredData = [];

function openModal(idx, data) {{
  const r = data[idx];
  const res = r.result || {{}};

  document.getElementById('m-com').textContent   = r.com_number || '—';
  document.getElementById('m-title').textContent = r.title || '—';
  document.getElementById('m-unit').textContent  = r.unit  || '';

  const score = res.score;
  document.getElementById('m-score-num').textContent = score != null ? score : '—';
  document.getElementById('m-score-bar').style.width = score != null ? score + '%' : '0%';
  document.getElementById('m-badge').innerHTML = decisionBadge(res.decision);

  document.getElementById('m-grade').textContent    = r.grade    || '—';
  document.getElementById('m-location').textContent = r.location || '—';
  document.getElementById('m-budget').textContent   = r.budget   || '—';
  document.getElementById('m-mgmt').textContent     = r.management_job === 'yes' ? 'Yes' : 'No';
  document.getElementById('m-pub').textContent      = r.pub_from ? `${{r.pub_from}} – ${{r.pub_to}}` : '—';
  document.getElementById('m-closing').textContent  = r.closing_date || '—';
  document.getElementById('m-jobid').textContent    = r.job_id || '—';
  const pdfEl = document.getElementById('m-pdf');
  if (r.file && r.file.endsWith('.pdf')) {{
    pdfEl.innerHTML = `<a href="notices/${{r.file}}" target="_blank">Open PDF ↗</a>`;
  }} else {{
    pdfEl.innerHTML = '—';
  }}
  document.getElementById('m-contact').innerHTML    = r.contact_email
    ? `<a href="mailto:${{r.contact_email}}">${{r.contact_email}}</a>` : '—';

  _currentCom = r.com_number || '';
  const sub = SUBMISSIONS[comSafe(r.com_number)];
  const submitBtn = document.getElementById('m-submit-btn');
  const submitDate = document.getElementById('m-submitted-date');
  if (sub) {{
    submitDate.textContent = fmtSubmittedDate(sub.submitted_at);
    submitBtn.textContent = 'Unmark';
    submitBtn.classList.add('submitted');
  }} else {{
    submitDate.textContent = '';
    submitBtn.textContent = 'Mark as Submitted';
    submitBtn.classList.remove('submitted');
  }}

  document.getElementById('m-reasoning').textContent = res.reasoning || '—';

  function fillList(id, items, empty) {{
    const el = document.getElementById(id);
    el.innerHTML = (items && items.length)
      ? items.map(s => `<li>${{s}}</li>`).join('')
      : `<li class="no-items">${{empty}}</li>`;
  }}
  fillList('m-strengths', res.matching_strengths, 'None identified');
  fillList('m-gaps',      res.gaps,               'No gaps identified');

  const kw = res.missing_keywords || [];
  document.getElementById('m-keywords').innerHTML = kw.length
    ? kw.map(k => `<span class="keyword-chip">${{k}}</span>`).join('')
    : '<span class="no-items">None</span>';

  const clSection = document.getElementById('m-cl-section');
  if (r.cover_letter && r.cover_letter_path) {{
    document.getElementById('m-cl-path').textContent = r.cover_letter_path;
    document.getElementById('m-cl-editor').value = r.cover_letter;
    document.getElementById('m-cl-status').textContent = '';
    document.getElementById('m-copy-btn').textContent = 'Copy path';
    clSection.style.display = '';
  }} else {{
    clSection.style.display = 'none';
  }}

  document.getElementById('modal-overlay').classList.add('open');
  document.body.style.overflow = 'hidden';
}}

function openCoverLetter(idx, data) {{
  openModal(idx, data);
  setTimeout(() => {{
    const section = document.getElementById('m-cl-section');
    if (section) section.scrollIntoView({{behavior:'smooth', block:'start'}});
  }}, 80);
}}

let _currentCom = '';

function copyPath() {{
  const path = document.getElementById('m-cl-path').textContent;
  navigator.clipboard.writeText(path).then(() => {{
    const btn = document.getElementById('m-copy-btn');
    btn.textContent = 'Copied!';
    setTimeout(() => {{ btn.textContent = 'Copy path'; }}, 1500);
  }});
}}

async function markSubmitted() {{
  const btn = document.getElementById('m-submit-btn');
  const safe = comSafe(_currentCom || document.getElementById('m-com').textContent);
  const isSubmitted = !!SUBMISSIONS[safe];
  try {{
    const res = await fetch('/api/mark_submitted', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{com_number: document.getElementById('m-com').textContent, submitted: !isSubmitted}}),
    }});
    if (res.ok) {{
      if (isSubmitted) {{
        delete SUBMISSIONS[safe];
        document.getElementById('m-submitted-date').textContent = '';
        btn.textContent = 'Mark as Submitted';
        btn.classList.remove('submitted');
      }} else {{
        const now = new Date().toISOString();
        SUBMISSIONS[safe] = {{submitted_at: now}};
        document.getElementById('m-submitted-date').textContent = fmtSubmittedDate(now);
        btn.textContent = 'Unmark';
        btn.classList.add('submitted');
      }}
      updateStats();
      render();
    }}
  }} catch {{ /* server not running — silent fail */ }}
}}

async function saveCoverLetter() {{
  const text = document.getElementById('m-cl-editor').value;
  const status = document.getElementById('m-cl-status');
  status.textContent = 'Saving…';
  try {{
    const res = await fetch('/api/save_edit', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{com_number: _currentCom, text}}),
    }});
    status.textContent = res.ok ? 'Saved ✓' : 'Save failed';
  }} catch {{ status.textContent = 'Error (server not running)'; }}
}}

async function generatePDF() {{
  const status = document.getElementById('m-cl-status');
  status.textContent = 'Generating PDF…';
  try {{
    const res = await fetch('/api/generate_pdf', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{com_number: _currentCom}}),
    }});
    if (res.ok) {{
      const data = await res.json();
      status.textContent = 'PDF ready ✓';
      window.open('/' + data.path, '_blank');
    }} else {{
      const data = await res.json().catch(() => ({{}}));
      status.textContent = 'PDF failed: ' + (data.error || 'unknown error');
    }}
  }} catch {{ status.textContent = 'Error (server not running)'; }}
}}

function closeModalDirect() {{
  document.getElementById('modal-overlay').classList.remove('open');
  document.body.style.overflow = '';
}}

function closeModal(e) {{
  if (e.target === document.getElementById('modal-overlay')) closeModalDirect();
}}

document.addEventListener('keydown', e => {{ if (e.key === 'Escape') closeModalDirect(); }});

['search','filter-decision','filter-status','filter-location','filter-budget']
  .forEach(id => document.getElementById(id).addEventListener('input', render));

document.querySelector('[data-key="score"]').classList.add('sorted-desc');
render();
</script>
</body>
</html>"""

    output_path.write_text(html, encoding="utf-8")
    logger.info(f"Generated dashboard: {output_path} ({n} records)")


def main():
    logging.basicConfig(level="INFO", format="%(asctime)s | %(levelname)s | %(message)s")
    input_path  = BASE / "vacancies.json"
    output_path = BASE / "dashboard.html"

    if not input_path.exists():
        raise FileNotFoundError(f"vacancies.json not found at {input_path}")

    records = json.loads(input_path.read_text(encoding="utf-8"))
    generate(records, output_path)
    print(f"Created {output_path} ({len(records)} jobs)")


if __name__ == "__main__":
    main()
