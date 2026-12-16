import csv
import datetime
import json
import pathlib
import re
import sys
from urllib.parse import unquote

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


def ensure_files():
    if not schedule_file.exists():
        with schedule_file.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "title", "status"])
            w.writerow(["09:00", "Daily Routine & Vault Check", "Scheduled"])
            w.writerow(["16:00", "Project Sync / Meeting Brief", "Scheduled"])
            w.writerow(["19:30", "Evening Workout & Break", "Scheduled"])

    if not calls_file.exists():
        with calls_file.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["timestamp", "caller", "channel", "note"])
            w.writerow(["System Ready", "No active call", "Phone Bridge", "Ready for incoming call/alert logs"])


def add_schedule_item(title, time_str="Next Slot"):
    ensure_files()
    now_t = time_str.strip() or datetime.datetime.now().strftime("%H:%M")
    with schedule_file.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([now_t, title.strip(), "Scheduled"])


def add_call_alert(caller, channel="Incoming Call", note="Logged via AEGIS-27"):
    ensure_files()
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with calls_file.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([ts, caller.strip() or "Unknown Caller", channel.strip(), note.strip()])


def run_task(task_text):
    ensure_files()
    task = (task_text or "").strip() or "Build AI video + voiceover + thumbnail pipeline"
    t = task.lower()

    rules = [
        ("Schedule & Meeting", ["meeting", "schedule", "routine", "reminder", "alarm", "calendar", "time"], "Assistant Planner + Briefing Node", "Schedule & Meeting Brief"),
        ("Call & Comms Alert", ["call", "calling", "caller", "ring", "phone alert", "message"], "Comms Monitor + Quick Reply Node", "Caller Alert & Response Draft"),
        ("Reasoning & Code", ["code", "script", "python", "html", "bug", "api", "app", "web", "ps1"], "Claude + Gemini + DeepSeek", "Architecture & Code Plan"),
        ("Video Editing", ["video", "edit", "reel", "cut", "caption", "montage"], "Script Node + Voice + Auto-Cut Engine", "Scene Timeline & Captions"),
        ("Image & Visuals", ["image", "logo", "poster", "thumbnail", "art", "design", "3d"], "Visual Prompt Node + Image Gen", "Keyframes & Layout Pack"),
        ("Voice & Audio", ["voice", "audio", "song", "music", "narration", "elevenlabs", "suno"], "Script Node + ElevenLabs / Audio Node", "Vocal & Sound Track"),
        ("Daily Ops & Lifestyle", ["cook", "recipe", "food", "meal", "gym", "tea"], "Fast Planner Agent", "Step-by-Step Action Plan"),
    ]

    domain, agents, artifact = "Multi-Modal Research", "Router + Claude/Gemini + Vault", "Structured Research Brief"
    for d, keys, ag, art in rules:
        if any(k in t for k in keys):
            domain, agents, artifact = d, ag, art
            break

    if domain == "Schedule & Meeting":
        add_schedule_item(task)
    elif domain == "Call & Comms Alert":
        add_call_alert(task, channel="Incoming Alert", note=artifact)

    words = [w for w in re.findall(r"[a-z0-9\-]{3,}", t) if w not in {"the", "and", "for", "with", "build", "create", "make", "how", "call", "meeting"}]
    learned_tags = sorted(set(words))[:6]

    if state_file.exists():
        state = json.loads(state_file.read_text(encoding="utf-8"))
    else:
        state = {"version": "1.0.0", "total_runs": 0, "evolved_notes": 0, "known_tags": []}

    state["total_runs"] += 1
    state["evolved_notes"] += 1
    new_tags = [w for w in learned_tags if w not in state["known_tags"]]
    state["known_tags"].extend(new_tags)
    minor = 1 + (state["total_runs"] // 5)
    patch = state["total_runs"] % 5
    state["version"] = f"1.{minor}.{patch}"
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
        f"# AEGIS-27 Evolved Note #{state['total_runs']}\n"
        f"- Version: {state['version']}\n"
        f"- Date: {now_str}\n"
        f"- Domain: {domain}\n"
        f"- Agents: {agents}\n"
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

    return {
        "status": "EVOLVED",
        "version": state["version"],
        "total_runs": state["total_runs"],
        "domain": domain,
        "agents": agents,
        "artifact": artifact,
        "new_tags": new_tags,
        "vault_note": str(note_path),
        "task": task,
    }


def get_dashboard_data():
    ensure_files()
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {"version": "1.0.0", "total_runs": 0, "known_tags": []}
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
        "schedules": list(reversed(schedules)),
        "calls": list(reversed(calls)),
        "runs": list(reversed(runs)),
    }


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--schedule":
        add_schedule_item(" ".join(args[2:]) or "New Schedule Item", args[1] if len(args) > 1 else "Next")
        print(json.dumps({"status": "SCHEDULE_ADDED"}, indent=2))
    elif args and args[0] == "--call":
        add_call_alert(" ".join(args[1:]) or "Incoming Call", channel="Phone Call", note="Logged from CLI/App")
        print(json.dumps({"status": "CALL_LOGGED"}, indent=2))
    elif args and args[0] == "--json":
        print(json.dumps(get_dashboard_data(), indent=2))
    else:
        res = run_task(unquote(" ".join(args)))
        print(json.dumps(res, indent=2))
