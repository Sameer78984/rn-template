"""Package manager configuration and switching (`pnpm`, `npm`, `yarn`, `bun`)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import ui
from .ui import run_step


PM_CONFIG = {
    "pnpm": {
        "package_manager_field": "pnpm@10.12.3",
        "only_allow": "npx only-allow pnpm",
        "install_cmd": "pnpm install",
        "add_cmd": "pnpm add",
        "remove_cmd": "pnpm remove",
        "run_prefix": "pnpm run ",
        "expo_prebuild": "pnpm expo prebuild",
        "files": {
            ".npmrc": "node-linker=hoisted\n",
        },
        "lockfiles": ["pnpm-lock.yaml"],
    },
    "npm": {
        "package_manager_field": "npm@10.9.0",
        "only_allow": "npx only-allow npm",
        "install_cmd": "npm install",
        "add_cmd": "npm install",
        "remove_cmd": "npm uninstall",
        "run_prefix": "npm run ",
        "expo_prebuild": "npx expo prebuild",
        "files": {
            ".npmrc": "legacy-peer-deps=false\n",
        },
        "lockfiles": ["package-lock.json"],
    },
    "yarn": {
        "package_manager_field": "yarn@4.6.0",
        "only_allow": "npx only-allow yarn",
        "install_cmd": "yarn install",
        "add_cmd": "yarn add",
        "remove_cmd": "yarn remove",
        "run_prefix": "yarn ",
        "expo_prebuild": "yarn expo prebuild",
        "files": {
            ".yarnrc.yml": "nodeLinker: node-modules\n",
        },
        "lockfiles": ["yarn.lock"],
    },
    "bun": {
        "package_manager_field": "bun@1.2.0",
        "only_allow": "npx only-allow bun",
        "install_cmd": "bun install",
        "add_cmd": "bun add",
        "remove_cmd": "bun remove",
        "run_prefix": "bun run ",
        "expo_prebuild": "bunx expo prebuild",
        "files": {
            "bunfig.toml": "[install]\npeer = true\nauto = \"fallback\"\n",
        },
        "lockfiles": ["bun.lock", "bun.lockb"],
    },
}

ALL_PM_FILES = {
    ".npmrc",
    ".yarnrc.yml",
    "bunfig.toml",
    "pnpm-lock.yaml",
    "package-lock.json",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
}


def apply_package_manager(pm: str, delete_others: bool, dry_run: bool) -> list[str]:
    """Configure package.json scripts, config files, and optionally delete other PM files."""
    changed: list[str] = []
    info = PM_CONFIG[pm]
    pkg_path = ui.ROOT / "package.json"

    if pkg_path.exists():
        raw = pkg_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        data["packageManager"] = info["package_manager_field"]

        scripts = data.get("scripts", {})
        if isinstance(scripts, dict):
            scripts["preinstall"] = info["only_allow"]
            scripts["prebuild"] = info["expo_prebuild"]
            for k, v in list(scripts.items()):
                if not isinstance(v, str):
                    continue
                if k in ("preinstall", "prebuild"):
                    continue
                # Normalize any existing pm run command to the selected package manager
                v = re.sub(r"\b(?:pnpm run |npm run |yarn |bun run )", info["run_prefix"], v)
                scripts[k] = v
            data["scripts"] = scripts

        new_raw = json.dumps(data, indent=2) + "\n"
        if new_raw != raw:
            if not dry_run:
                pkg_path.write_text(new_raw, encoding="utf-8")
            changed.append(f"package.json (configured for {pm})")

    # Ensure selected package manager config files exist
    keep_files = set(info["files"].keys()) | set(info["lockfiles"])
    for rel_name, content in info["files"].items():
        fpath = ui.ROOT / rel_name
        if not fpath.exists():
            if not dry_run:
                fpath.write_text(content, encoding="utf-8")
            changed.append(f"created {rel_name}")

    # Optionally delete files belonging to other package managers
    if delete_others:
        for rel_name in sorted(ALL_PM_FILES - keep_files):
            fpath = ui.ROOT / rel_name
            if fpath.exists():
                if not dry_run:
                    fpath.unlink()
                changed.append(f"removed {rel_name}")

    return changed




def detect_current_pm() -> str:
    pkg_json = ui.ROOT / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            pm_field = str(data.get("packageManager", ""))
            for name in ("pnpm", "npm", "yarn", "bun"):
                if pm_field.startswith(f"{name}@"):
                    return name
        except json.JSONDecodeError:
            pass
    return "pnpm"




def run_orchestrator_actions(pm: str, do_install: bool, do_verify: bool, dry_run: bool) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    pm_info = PM_CONFIG[pm]
    run_base = pm_info["run_prefix"].strip().split()
    if do_install:
        install_cmd = pm_info["install_cmd"].split()
        if dry_run:
            results.append({"step": "install", "command": " ".join(install_cmd), "ok": True, "dry_run": True})
        else:
            results.append(run_step(install_cmd, "install"))
    if do_verify:
        for script in ("type-check", "lint", "lint:translations", "test"):
            cmd = [*run_base, script]
            if dry_run:
                results.append({"step": f"verify:{script}", "command": " ".join(cmd), "ok": True, "dry_run": True})
            else:
                res = run_step(cmd, f"verify:{script}")
                results.append(res)
                if not res["ok"]:
                    break
    return results


