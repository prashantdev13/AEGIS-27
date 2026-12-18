import csv
import json
import pathlib

root = pathlib.Path(r"C:\AEGIS-27")
jiwa_root = root / "03_Agent_Pipelines" / "jiwa"
out_json = root / "00_System_Index" / "jiwa_manifest.json"
notices_md = root / "03_Agent_Pipelines" / "jiwa" / "THIRD_PARTY_NOTICES.md"

def scan_jiwa():
    if not jiwa_root.exists():
        return {"status": "MISSING", "modules": [], "licenses": []}
    modules = []
    licenses = []
    for p in jiwa_root.rglob("*"):
        if p.is_file():
            name_l = p.name.lower()
            if "licen" in name_l or "notice" in name_l:
                licenses.append(str(p.relative_to(root)))
            if p.suffix.lower() in {".py", ".js", ".ts", ".ps1", ".sh"} and "test" not in p.parts:
                modules.append(str(p.relative_to(root)))
    manifest = {
        "status": "DETECTED",
        "module_count": len(modules),
        "sample_modules": sorted(modules)[:40],
        "licenses_preserved": sorted(set(licenses)),
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    lines = [
        "# Third-Party Notices — Jiwa Module",
        "",
        "Original license and attribution files preserved inside `03_Agent_Pipelines/jiwa`:",
        "",
    ]
    for lic in manifest["licenses_preserved"] or ["No LICENSE file detected during scan; verify upstream repo."]:
        lines.append(f"- `{lic}`")
    notices_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return manifest

if __name__ == "__main__":
    print(json.dumps(scan_jiwa(), indent=2))
