import csv
import datetime
import json
import pathlib
import re
import subprocess
import sys
import threading
from urllib.parse import unquote

sys.path.insert(0, r"C:\AEGIS-27\03_Agent_Pipelines")
import jiwa_bridge

root = pathlib.Path(r"C:\AEGIS-27")
idx_dir = root / "00_System_Index"
vault_dir = root / "01_AI_Vault" / "Evolved_Notes"
reg_dir = root / "02_Agent_Registry"
for d in (idx_dir, vault_dir, reg_dir):
    d.mkdir(parents=True, exist_ok=True)

schedule_file = idx_dir / "schedule_log.csv"
calls_file = idx_dir / "comms_alerts.csv"
state_file = idx_dir / "evolution_state.json"
cap_file = reg_dir / "learned_capabilities.csv"
log_file = idx_dir / "pipeline_runs.csv"
sync_status_file = idx_dir / "github_sync_status.json"

_sync_lock = threading.Lock()
_debounce_timer = None
_debounce_lock = threading.Lock()


def _write_sync_status(status, message):
    payload = {
        "status": status,
        "message": message,
        "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    sync_status_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def get_sync_status():
    if sync_status_file.exists():
        try:
            return json.loads(sync_status_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"status": "IDLE", "message": "Auto-GitHub sync ready", "updated_at": ""}


def sync_to_github(reason="Auto update"):
    with _sync_lock:
        try:
            if not (root / ".git").exists():
                return _write_sync_status("SKIPPED", "Not a git repository")
            st = subprocess.run(["git", "status", "--porcelain"], cwd=str(root), capture_output=True, text=True, timeout=20)
            if st.returncode != 0:
                return _write_sync_status("ERROR", (st.stderr or st.stdout or "git status failed").strip()[:200])
            if not st.stdout.strip():
                return _write_sync_status("UP_TO_DATE", "No new changes to push")
            _write_sync_status("SYNCING", f"Pushing: {reason}")
            subprocess.run(["git", "add", "."], cwd=str(root), check=True, timeout=30)
            msg = f"AEGIS-27 v2 auto-sync: {reason[:60]} ({datetime.datetime.now().strftime('%H:%M:%S')})"
            cm = subprocess.run(["git", "commit", "-m", msg], cwd=str(root), capture_output=True, text=True, timeout=30)
            if cm.returncode != 0:
                out = (cm.stdout + " " + cm.stderr).strip()
                if "nothing to commit" in out.lower():
                    return _write_sync_status("UP_TO_DATE", "Nothing to commit")
                return _write_sync_status("ERROR", out[:200])
            ps = subprocess.run(["git", "push"], cwd=str(root), capture_output=True, text=True, timeout=60)
            if ps.returncode != 0:
                return _write_sync_status("ERROR", (ps.stderr or ps.stdout or "git push failed").strip()[:200])
            return _write_sync_status("SYNCED", f"Pushed: {reason[:70]}")
        except Exception as e:
            return _write_sync_status("ERROR", str(e)[:200])


def trigger_auto_sync(reason="Auto update", delay_sec=20):
    global _debounce_timer
    _write_sync_status("QUEUED", f"Queued ({delay_sec}s): {reason[:60]}")
    with _debounce_lock:
        if _debounce_timer is not None:
            _debounce_timer.cancel()
        t = threading.Timer(delay_sec, lambda: sync_to_github(reason))
        t.daemon = True
        _debounce_timer = t
        t.start()


def ensure_files():
    if not schedule_file.exists():
        with schedule_file.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "title", "priority", "status"])
            w.writerow(["09:00", "Daily Routine & Vault Check", "Normal", "Scheduled"])
            w.writerow(["16:00", "Project Sync / Meeting Brief", "High", "Scheduled"])
            w.writerow(["19:30", "Evening Workout & Break", "Normal", "Scheduled"])

    if not calls_file.exists():
        with calls_file.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["timestamp", "caller", "triage", "channel", "note"])
            w.writerow(["System Ready", "No active call", "Idle", "Phone Bridge", "Ready for incoming call/alert logs"])


def classify_caller(caller_text):
    t = (caller_text or "").lower()
    if any(k in t for k in ["mom", "dad", "family", "urgent", "client", "boss"]):
        return "VIP / Priority", "Will call back shortly; send brief update."
    if any(k in t for k in ["spam", "loan", "promo", "offer"]):
        return "Low / Promo", "Screen or ignore unless expected."
    return "Standard", "Logged for follow-up brief."


def add_schedule_item(title, time_str="Next Slot", priority="Normal", auto_push=True):
    ensure_files()
    now_t = (time_str or "").strip() or datetime.datetime.now().strftime("%H:%M")
    clean_title = (title or "").strip() or "Schedule Item"
    conflict = False
    if schedule_file.exists():
        with schedule_file.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("time", "").strip() == now_t and now_t != "Next Slot":
                    conflict = True
                    break
    status = "Conflict Check" if conflict else "Scheduled"
    with schedule_file.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([now_t, clean_title, priority, status])
    if auto_push:
        trigger_auto_sync(f"Schedule: {clean_title}")
    return {"time": now_t, "title": clean_title, "priority": priority, "status": status, "conflict": conflict}


def add_call_alert(caller, channel="Incoming Call", note="Logged via AEGIS-27", auto_push=True):
    ensure_files()
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    clean_caller = (caller or "").strip() or "Unknown Caller"
    triage, draft = classify_caller(clean_caller + " " + note)
    full_note = f"{note.strip()} | Draft: {draft}"
    with calls_file.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([ts, clean_caller, triage, (channel or "Incoming Call").strip(), full_note])
    if auto_push:
        trigger_auto_sync(f"Call Alert: {clean_caller}")
    return {"timestamp": ts, "caller": clean_caller, "triage": triage, "draft": draft}


def run_task(task_text, auto_push=True):
    ensure_files()
    jiwa_manifest = jiwa_bridge.scan_jiwa()
    task = (task_text or "").strip() or "Build AI video + voiceover + thumbnail pipeline"
    t = task.lower()

    rules = [
        ("Schedule & Meeting", ["meeting", "schedule", "routine", "reminder", "alarm", "calendar", "time"], "Assistant Planner + Briefing Node", "Schedule & Meeting Brief"),
        ("Call & Comms Alert", ["call", "calling", "caller", "ring", "phone alert", "message"], "Comms Monitor + Triage Node", "Caller Alert & Reply Draft"),
        ("Reasoning & Code", ["code", "script", "python", "html", "bug", "api", "app", "web", "ps1"], "Claude + Gemini + DeepSeek", "Architecture & Code Plan"),
        ("Voice & Jiwa Bridge", ["voice", "audio", "wake", "whisper", "song", "music"], "Jiwa Bridge + Audio Node", "Voice/Wake Pipeline Brief"),
        ("Video & Visuals", ["video", "edit", "image", "logo", "poster", "thumbnail", "design"], "Visual & Timeline Node", "Keyframes & Scene Plan"),
    ]

    domain, agents, artifact = "Multi-Modal Research", "Router + Vault + Jiwa", "Structured Research Brief"
    for d, keys, ag, art in rules:
        if any(k in t for k in keys):
            domain, agents, artifact = d, ag, art
            break

    if domain == "Schedule & Meeting":
        add_schedule_item(task, priority="High", auto_push=False)
    elif domain == "Call & Comms Alert":
        add_call_alert(task, channel="Incoming Alert", note=artifact, auto_push=False)

    words = [w for w in re.findall(r"[a-z0-9\-]{3,}", t) if w not in {"the", "and", "for", "with", "build", "create", "make", "how", "call", "meeting"}]
    learned_tags = sorted(set(words))[:6]

    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {"version": "2.0.0", "total_runs": 0, "evolved_notes": 0, "known_tags": []}
    state["total_runs"] += 1
    state["evolved_notes"] += 1
    new_tags = [w for w in learned_tags if w not in state["known_tags"]]
    state["known_tags"].extend(new_tags)
    state["version"] = f"2.{state['total_runs'] // 5}.{state['total_runs'] % 5}"
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    state["last_updated"] = now_str
    state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")

    write_cap_header = not cap_file.exists()
    with cap_file.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_cap_header:
            w.writerow(["timestamp", "version", "domain", "agents", "new_tags", "task"])
        w.writerow([now_str, state["version"], domain, agents, ", ".join(new_tags), task])

    slug = re.sub(r"[^a-z0-9]+", "_", t).strip("_")[:35] or "task"
    note_path = vault_dir / f"run_{state['total_runs']:04d}_{slug}.md"
    note_path.write_text(
        f"# AEGIS-27 v2 Evolved Note #{state['total_runs']}\n"
        f"- Version: {state['version']}\n"
        f"- Date: {now_str}\n"
        f"- Domain: {domain}\n"
        f"- Agents: {agents}\n"
        f"- Jiwa Modules Detected: {jiwa_manifest.get('module_count', 0)}\n"
        f"- Artifact: {artifact}\n"
        f"- Tags Learned: {', '.join(new_tags) or 'none new'}\n"
        f"- Task: {task}\n",
        encoding="utf-8",
    )

    write_log_header = not log_file.exists()
    with log_file.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_log_header:
            w.writerow(["timestamp", "version", "domain", "agents", "artifact", "note_file", "task"])
        w.writerow([now_str, state["version"], domain, agents, artifact, note_path.name, task])

    if auto_push:
        trigger_auto_sync(f"v2 Run #{state['total_runs']}: {task[:45]}")

    return {
        "status": "EVOLVED_V2",
        "version": state["version"],
        "total_runs": state["total_runs"],
        "domain": domain,
        "agents": agents,
        "jiwa_modules": jiwa_manifest.get("module_count", 0),
        "artifact": artifact,
        "new_tags": new_tags,
        "vault_note": str(note_path),
        "task": task,
        "github_sync": get_sync_status(),
    }


def get_dashboard_data():
    ensure_files()
    jiwa_manifest = jiwa_bridge.scan_jiwa()
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {"version": "2.0.0", "total_runs": 0, "known_tags": []}
    with schedule_file.open("r", encoding="utf-8") as f:
        schedules = list(csv.DictReader(f))[-8:]
    with calls_file.open("r", encoding="utf-8") as f:
        calls = list(csv.DictReader(f))[-8:]
    runs = []
    if log_file.exists():
        with log_file.open("r", encoding="utf-8") as f:
            runs = list(csv.DictReader(f))[-8:]
    return {
        "state": state,
        "jiwa": jiwa_manifest,
        "schedules": list(reversed(schedules)),
        "calls": list(reversed(calls)),
        "runs": list(reversed(runs)),
        "github_sync": get_sync_status(),
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--scan-jiwa":
        print(json.dumps(jiwa_bridge.scan_jiwa(), indent=2))
    elif args and args[0] == "--schedule":
        res = add_schedule_item(" ".join(args[2:]) or "New Schedule Item", args[1] if len(args) > 1 else "Next", auto_push=True)
        print(json.dumps({"status": "SCHEDULE_ADDED", "item": res, "github_sync": get_sync_status()}, indent=2))
    elif args and args[0] == "--call":
        res = add_call_alert(" ".join(args[1:]) or "Incoming Call", channel="Phone Call", note="Logged from CLI/App", auto_push=True)
        print(json.dumps({"status": "CALL_LOGGED", "item": res, "github_sync": get_sync_status()}, indent=2))
    elif args and args[0] == "--sync":
        print(json.dumps(sync_to_github("Manual CLI sync"), indent=2))
    elif args and args[0] == "--json":
        print(json.dumps(get_dashboard_data(), indent=2))
    else:
        print(json.dumps(run_task(unquote(" ".join(args)), auto_push=True), indent=2))
