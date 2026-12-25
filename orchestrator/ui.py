"""Core paths, terminal UI helpers, input validators, state persistence, and process runner."""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional
from uuid import UUID

# Repo root is one level above `orchestrator/`
ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT / ".rn-template.json"
USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


def get_state_file() -> Path:
    return ROOT / ".rn-template.json"


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def bold(text: str) -> str:
    return _c("1", text)


def cyan(text: str) -> str:
    return _c("36", text)


def green(text: str) -> str:
    return _c("32", text)


def yellow(text: str) -> str:
    return _c("33", text)


def red(text: str) -> str:
    return _c("31", text)


def dim(text: str) -> str:
    return _c("2", text)


def slugify(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return s or "myapp"


def schemify(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]", "", value.strip().lower())
    if not s or not s[0].isalpha():
        s = "app" + s
    return s


def validate_package_id(value: str) -> Optional[str]:
    pattern = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$"
    if not re.match(pattern, value):
        return (
            "Must be reverse-DNS format with lowercase segments "
            "(e.g. com.yourcompany.myapp)."
        )
    return None


def validate_slug(value: str) -> Optional[str]:
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", value):
        return "Use lowercase letters, numbers, and hyphens only."
    return None


def validate_scheme(value: str) -> Optional[str]:
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*$", value):
        return "Must start with a letter and contain only letters, digits, +, ., or -."
    return None


def validate_uuid_or_empty(value: str) -> Optional[str]:
    if value == "":
        return None
    if not re.match(
        r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
        value,
    ):
        return "Must be a valid UUID or left blank to configure later with `eas init`."
    return None


def validate_semver(value: str) -> Optional[str]:
    if not re.match(r"^\d+\.\d+\.\d+(-[a-zA-Z0-9.-]+)?$", value):
        return "Use semantic versioning format (e.g. 1.0.0)."
    return None


def validate_url_or_empty(value: str) -> Optional[str]:
    if value == "":
        return None
    if not re.match(r"^https?://.+", value):
        return "Must start with http:// or https:// (or leave blank)."
    return None


def validate_hex_color(value: str) -> Optional[str]:
    if not re.match(r"^#[0-9a-fA-F]{6}$", value):
        return "Use 6-digit hex color format (e.g. #2E3C4B)."
    return None


def prompt(
    label: str,
    default: str = "",
    validator: Optional[Callable[[str], Optional[str]]] = None,
    allow_empty: bool = False,
) -> str:
    while True:
        suffix = f" {dim(f'[{default}]')}" if default else ""
        try:
            raw = input(f"{cyan('?')} {bold(label)}{suffix}: ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{yellow('Setup cancelled.')}")
            sys.exit(1)

        value = raw if raw != "" else default
        if not value and not allow_empty:
            print(f"  {red('✗')} This field is required.")
            continue
        if validator:
            err = validator(value)
            if err:
                print(f"  {red('✗')} {err}")
                continue
        return value


def prompt_bool(label: str, default: bool = False) -> bool:
    hint = "Y/n" if default else "y/N"
    while True:
        try:
            raw = input(f"{cyan('?')} {bold(label)} {dim(f'({hint})')}: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{yellow('Setup cancelled.')}")
            sys.exit(1)

        if raw == "":
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print(f"  {red('✗')} Please answer y or n.")




def _remove_readonly(func: Callable, path: str, _exc: object) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def rmtree_force(path: Path) -> None:
    """Remove a directory tree, clearing read-only attributes (e.g. Windows .git/objects)."""
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_remove_readonly)
    else:
        shutil.rmtree(path, onerror=_remove_readonly)


def update_file(path: Path, transform: Callable[[str], str], dry_run: bool) -> bool:
    if not path.exists():
        return False
    original = path.read_text(encoding="utf-8")
    updated = transform(original)
    if updated == original:
        return False
    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True





def _installed_in_project(pkgs: list[str]) -> list[str]:
    """Return packages from `pkgs` that exist in node_modules/ or package.json deps."""
    present: set[str] = set()
    nm_dir = ROOT / "node_modules"
    for pkg in pkgs:
        if (nm_dir / Path(*pkg.split("/"))).exists():
            present.add(pkg)
    pkg_path = ROOT / "package.json"
    if pkg_path.exists():
        try:
            deps = json.loads(pkg_path.read_text(encoding="utf-8")).get("dependencies", {})
            for pkg in pkgs:
                if pkg in deps:
                    present.add(pkg)
        except Exception:
            pass
    return [pkg for pkg in pkgs if pkg in present]




def load_state() -> Optional[dict[str, object]]:
    if not get_state_file().exists():
        return None
    try:
        data = json.loads(get_state_file().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def save_state(cfg: dict[str, object], dry_run: bool) -> None:
    if dry_run:
        return
    payload = {
        "initialized": True,
        "name": cfg.get("name"),
        "slug": cfg.get("slug"),
        "package": cfg.get("package"),
        "bundle_id": cfg.get("bundle_id"),
        "scheme": cfg.get("scheme"),
        "owner": cfg.get("owner"),
        "eas_project_id": cfg.get("eas_project_id"),
        "version": cfg.get("version"),
        "api_url": cfg.get("api_url"),
        "repo_url": cfg.get("repo_url"),
        "bg_color": cfg.get("bg_color"),
        "pm": cfg.get("pm", "pnpm"),
        "mode": cfg.get("mode", "dev-build"),
        "ndk_version": cfg.get("ndk_version", "auto"),
        "reanimated_cxx_dir": cfg.get("reanimated_cxx_dir", ""),
        "auth_provider": cfg.get("auth_provider", "custom"),
        "oauth_providers": cfg.get("oauth_providers", ["google", "microsoft"]),
    }
    get_state_file().write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")




def run_step(cmd: list[str], label: str) -> dict[str, object]:
    cmd_str = " ".join(cmd)
    resolved_bin = shutil.which(cmd[0])
    if not resolved_bin:
        return {
            "step": label,
            "command": cmd_str,
            "ok": False,
            "returncode": 127,
            "stdout_tail": "",
            "stderr_tail": f"Command not found on PATH: {cmd[0]}. Install it or run `{cmd_str}` manually.",
        }
    try:
        res = subprocess.run(
            [resolved_bin, *cmd[1:]],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        return {
            "step": label,
            "command": cmd_str,
            "ok": False,
            "returncode": 1,
            "stdout_tail": "",
            "stderr_tail": str(exc),
        }
    return {
        "step": label,
        "command": cmd_str,
        "ok": res.returncode == 0,
        "returncode": res.returncode,
        "stdout_tail": res.stdout[-800:] if res.stdout else "",
        "stderr_tail": res.stderr[-800:] if res.stderr else "",
    }


