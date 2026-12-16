import http.server
import json
import socket
import socketserver
import threading
import webbrowser
from urllib.parse import parse_qs, urlparse
import sys

sys.path.insert(0, r"C:\AEGIS-27\03_Agent_Pipelines")
import aegis_engine as eng

PORT = 8727


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>AEGIS-27 Assistant Hub</title>
<style>
  :root { --bg:#0b0f17; --card:#131a26; --border:#243044; --text:#e6edf7; --muted:#93a4bc; --accent:#38bdf8; --ok:#22c55e; }
  * { box-sizing:border-box; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
  body { margin:0; background:var(--bg); color:var(--text); padding:16px; }
  .wrap { max-width:1040px; margin:0 auto; }
  .top { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; background:var(--card); border:1px solid var(--border); padding:14px 18px; border-radius:14px; }
  .badge { background:#0f293a; color:var(--accent); border:1px solid #1e4d6b; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:600; }
  .grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap:14px; margin-top:14px; }
  .card { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:16px; }
  h2 { margin:0 0 10px; font-size:16px; color:var(--accent); }
  input, button { width:100%; padding:10px 12px; border-radius:10px; border:1px solid var(--border); background:#0c111a; color:var(--text); margin-top:8px; font-size:14px; }
  button { background:var(--accent); color:#06131c; font-weight:700; border:none; cursor:pointer; }
  button.sec { background:#1c2738; color:var(--text); border:1px solid var(--border); }
  .item { padding:10px; border-radius:10px; background:#0d131d; border:1px solid #1d2738; margin-top:8px; font-size:13px; }
  .muted { color:var(--muted); font-size:12px; }
  pre { background:#090d14; padding:10px; border-radius:10px; overflow:auto; font-size:12px; color:#a5f3fc; border:1px solid #1b2638; }
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <div style="font-size:20px;font-weight:800;">AEGIS-27 <span class="muted">Desktop + Phone Sync</span></div>
      <div class="muted" id="meta">Loading state...</div>
    </div>
    <span class="badge" id="verBadge">v1.0.0</span>
  </div>

  <div class="grid">
    <div class="card">
      <h2>Command & Agent Router</h2>
      <form id="taskForm">
        <input type="text" id="taskInput" placeholder="e.g. Meeting at 5pm, incoming call from Mom, build app..." required />
        <button type="submit">Run & Evolve</button>
      </form>
      <pre id="lastResult">Ready for command...</pre>
    </div>

    <div class="card">
      <h2>Schedule & Meetings</h2>
      <form id="schedForm">
        <input type="text" id="schedTime" placeholder="Time (e.g. 17:00)" />
        <input type="text" id="schedTitle" placeholder="Meeting or task title" required />
        <button type="submit" class="sec">Add Schedule</button>
      </form>
      <div id="schedList"></div>
    </div>

    <div class="card">
      <h2>Caller & Comms Alerts</h2>
      <form id="callForm">
        <input type="text" id="callerInput" placeholder="Who is calling / alert source?" required />
        <button type="submit" class="sec">Log Caller Alert</button>
      </form>
      <div id="callList"></div>
    </div>
  </div>

  <div class="card" style="margin-top:14px;">
    <h2>Recent Vault & Pipeline Runs</h2>
    <div id="runsList"></div>
  </div>
</div>

<script>
async function refreshAll() {
  const res = await fetch('/api/state');
  const data = await res.json();
  document.getElementById('verBadge').textContent = 'v' + (data.state.version || '1.0.0');
  document.getElementById('meta').textContent = 'Total Runs: ' + (data.state.total_runs || 0) + ' | Learned Tags: ' + ((data.state.known_tags || []).length);

  document.getElementById('schedList').innerHTML = (data.schedules || []).map(s =>
    `<div class="item"><b>${s.time || ''}</b> — ${s.title || ''} <span class="muted">(${s.status || ''})</span></div>`
  ).join('') || '<div class="muted">No schedule items</div>';

  document.getElementById('callList').innerHTML = (data.calls || []).map(c =>
    `<div class="item"><b>${c.caller || ''}</b> <span class="muted">[${c.channel || ''}]</span><div class="muted">${c.timestamp || ''} — ${c.note || ''}</div></div>`
  ).join('') || '<div class="muted">No call alerts</div>';

  document.getElementById('runsList').innerHTML = (data.runs || []).map(r =>
    `<div class="item"><b>${r.domain || ''}</b> → <span>${r.task || ''}</span><div class="muted">Agents: ${r.agents || ''} | Note: ${r.note_file || ''}</div></div>`
  ).join('') || '<div class="muted">No runs yet</div>';
}

document.getElementById('taskForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const task = document.getElementById('taskInput').value.trim();
  if (!task) return;
  const r = await fetch('/api/task', { method:'POST', headers:{'Content-Type':'application/x-www-form-urlencoded'}, body:'task=' + encodeURIComponent(task) });
  const out = await r.json();
  document.getElementById('lastResult').textContent = JSON.stringify(out, null, 2);
  document.getElementById('taskInput').value = '';
  refreshAll();
});

document.getElementById('schedForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const time = document.getElementById('schedTime').value.trim();
  const title = document.getElementById('schedTitle').value.trim();
  if (!title) return;
  await fetch('/api/schedule', { method:'POST', headers:{'Content-Type':'application/x-www-form-urlencoded'}, body:'time=' + encodeURIComponent(time) + '&title=' + encodeURIComponent(title) });
  document.getElementById('schedTitle').value = '';
  refreshAll();
});

document.getElementById('callForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const caller = document.getElementById('callerInput').value.trim();
  if (!caller) return;
  await fetch('/api/call', { method:'POST', headers:{'Content-Type':'application/x-www-form-urlencoded'}, body:'caller=' + encodeURIComponent(caller) });
  document.getElementById('callerInput').value = '';
  refreshAll();
});

refreshAll();
setInterval(refreshAll, 5000);
</script>
</body>
</html>
"""


class AegisHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, payload, code=200):
        raw = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            self._send_json(eng.get_dashboard_data())
        else:
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8", errors="replace")
        form = parse_qs(body)
        parsed = urlparse(self.path)

        if parsed.path == "/api/task":
            task = form.get("task", [""])[0]
            self._send_json(eng.run_task(task))
        elif parsed.path == "/api/schedule":
            t = form.get("time", [""])[0]
            title = form.get("title", [""])[0]
            eng.add_schedule_item(title, t)
            self._send_json({"status": "OK"})
        elif parsed.path == "/api/call":
            caller = form.get("caller", [""])[0]
            eng.add_call_alert(caller)
            self._send_json({"status": "OK"})
        else:
            self._send_json({"error": "Not found"}, 404)


class ReusableTCPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    ip = get_local_ip()
    server = ReusableTCPServer(("0.0.0.0", PORT), AegisHandler)
    desktop_url = f"http://127.0.0.1:{PORT}"
    phone_url = f"http://{ip}:{PORT}"
    print(f"\n=== AEGIS-27 DESKTOP + PHONE HUB RUNNING ===")
    print(f"Desktop URL : {desktop_url}")
    print(f"Phone URL   : {phone_url}  (Same Wi-Fi / Hotspot)")
    print("Press Ctrl+C to stop.\n")
    threading.Timer(1.0, lambda: webbrowser.open(desktop_url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping AEGIS-27 Hub...")
        server.server_close()
