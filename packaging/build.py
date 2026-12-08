#!/usr/bin/env python3
"""Reproducible allowlisted archives and local marketplace, no third-party inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_FILES = (
    "plugin.json", "mcp.json", "README.md", "LICENSE",
    "intent_sift/__init__.py", "intent_sift/policy.py", "intent_sift/inbox.py",
    "intent_sift/local.py", "intent_sift/__main__.py", "intent_sift/mcp_server.py",
    "intent_sift/README.md", "intent_sift/telegram.py",
)
SKILL = "skills/intent-sift/SKILL.md"


def read(relative):
    path = ROOT / relative
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or linked allowlisted source")
    return path.read_bytes()


def write_zip(path, entries):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, content in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    canonical = read(SKILL)
    plugin = {name: read("packaging/plugin-readme.md" if name == "README.md" else name)
              for name in PLUGIN_FILES}
    plugin[SKILL] = canonical + read("packaging/plugin-supplement.md")
    standalone = {"intent-sift/SKILL.md": canonical,
                  "intent-sift/LICENSE": read("LICENSE"),
                  "intent-sift/README.md": read("packaging/standalone-readme.md")}
    agents_md = {"AGENTS.md": read("integrations/agents-md/AGENTS.md"),
                 "README.md": read("integrations/agents-md/README.md"),
                 "LICENSE": read("LICENSE")}
    marketplace = {".agents/plugins/marketplace.json": read("packaging/marketplace.json")}
    marketplace.update({"plugins/intent-sift/" + name: content for name, content in plugin.items()})
    target = output / "marketplace"
    # Never erase unrelated files or follow stale links while rebuilding.
    if target.is_symlink():
        raise ValueError("refusing linked marketplace output")
    if target.exists():
        for path in target.rglob("*"):
            if path.is_symlink() or path.is_file() and path.relative_to(target).as_posix() not in marketplace:
                raise ValueError("unexpected marketplace file; move old output before rebuilding")
        shutil.rmtree(target)
    for name, content in marketplace.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    archives = {"intent-sift-skill.zip": standalone, "intent-sift-plugin.zip": plugin,
                "intent-sift-marketplace.zip": marketplace,
                "intent-sift-agents-md.zip": agents_md}
    for name, entries in archives.items():
        if (output / name).is_symlink():
            raise ValueError("refusing linked archive output")
        write_zip(output / name, entries)
    manifest = {
        "version": "0.1.0", "canonical_skill_sha256": hashlib.sha256(canonical).hexdigest(),
        "archives": {name: {"sha256": hashlib.sha256((output / name).read_bytes()).hexdigest(),
                            "files": sorted(entries)} for name, entries in archives.items()},
    }
    manifest_path = output / "build-manifest.json"
    if manifest_path.is_symlink():
        raise ValueError("refusing linked manifest output")
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    result = build(args.output)
    print(json.dumps({"version": result["version"], "archives": sorted(result["archives"])}))


if __name__ == "__main__":
    main()
