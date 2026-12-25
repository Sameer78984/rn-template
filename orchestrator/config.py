"""Project identity, store IDs, Expo/EAS, branding, and cleanup configuration."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from . import ui
from .ui import rmtree_force, schemify, slugify, update_file


def detect_current_values() -> dict[str, str]:
    values = {
        "name": "rn-template",
        "slug": "rn-template",
        "package": "com.sameer.rntemplate",
        "bundle_id": "com.sameer.rntemplate",
        "scheme": "rntemplate",
        "owner": "sameer",
        "eas_project_id": "",
        "version": "1.0.0",
        "api_url": "https://dummyjson.com/",
        "repo_url": "",
        "bg_color": "#0E1629",
    }
    env_ts = ui.ROOT / "env.ts"
    if env_ts.exists():
        txt = env_ts.read_text(encoding="utf-8")
        m = re.search(r"const NAME = '([^']+)'", txt)
        if m:
            values["name"] = m.group(1)
        m = re.search(r"PACKAGES\s*=\s*\{[^}]*production:\s*'([^']+)'", txt, re.S)
        if m:
            values["package"] = m.group(1)
        m = re.search(r"BUNDLE_IDS\s*=\s*\{[^}]*production:\s*'([^']+)'", txt, re.S)
        if m:
            values["bundle_id"] = m.group(1)
        m = re.search(r"SCHEMES\s*=\s*\{[^}]*production:\s*'([^']+)'", txt, re.S)
        if m:
            values["scheme"] = m.group(1)

    app_cfg = ui.ROOT / "app.config.ts"
    if app_cfg.exists():
        txt = app_cfg.read_text(encoding="utf-8")
        m = re.search(r"const EXPO_ACCOUNT_OWNER = '([^']*)'", txt)
        if m:
            values["owner"] = m.group(1)
        m = re.search(r"const EAS_PROJECT_ID = '([^']*)'", txt)
        if m:
            values["eas_project_id"] = m.group(1)
        m = re.search(r"slug:\s*'([^']+)'", txt)
        if m:
            values["slug"] = m.group(1)
        m = re.search(r"backgroundColor:\s*'(#[0-9a-fA-F]{6})'", txt)
        if m:
            values["bg_color"] = m.group(1)

    pkg_json = ui.ROOT / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            values["version"] = data.get("version", values["version"])
            repo = data.get("repository", {})
            if isinstance(repo, dict):
                url = repo.get("url", "")
                values["repo_url"] = url.replace("git+", "", 1) if url.startswith("git+") else url
        except json.JSONDecodeError:
            pass

    dotenv = ui.ROOT / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            if line.startswith("EXPO_PUBLIC_API_URL="):
                values["api_url"] = line.split("=", 1)[1].strip()
                break

    return values






def apply_config(cfg: dict[str, object], dry_run: bool) -> list[str]:
    changed: list[str] = []

    name = str(cfg["name"])
    slug = str(cfg["slug"])
    package = str(cfg["package"])
    bundle_id = str(cfg["bundle_id"])
    scheme = str(cfg["scheme"])
    owner = str(cfg["owner"])
    eas_project_id = str(cfg["eas_project_id"])
    version = str(cfg["version"])
    api_url = str(cfg["api_url"])
    repo_url = str(cfg["repo_url"])
    bg_color = str(cfg["bg_color"])

    # 1. package.json
    pkg_path = ui.ROOT / "package.json"
    if pkg_path.exists():
        raw = pkg_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        data["name"] = slug
        data["version"] = version
        if repo_url:
            git_url = repo_url if repo_url.startswith("git+") else f"git+{repo_url}"
            data["repository"] = {"type": "git", "url": git_url}
        elif "repository" in data:
            del data["repository"]
        if isinstance(data.get("scripts"), dict) and "e2e-test" in data["scripts"]:
            data["scripts"]["e2e-test"] = re.sub(
                r"APP_ID=[^\s]+",
                f"APP_ID={package}.development",
                data["scripts"]["e2e-test"],
            )
        new_raw = json.dumps(data, indent=2) + "\n"
        if new_raw != raw:
            if not dry_run:
                pkg_path.write_text(new_raw, encoding="utf-8")
            changed.append("package.json")

    # 2. app.config.ts
    def patch_app_config(txt: str) -> str:
        txt = re.sub(
            r"const EXPO_ACCOUNT_OWNER = '[^']*';",
            f"const EXPO_ACCOUNT_OWNER = '{owner}';",
            txt,
        )
        txt = re.sub(
            r"const EAS_PROJECT_ID = '[^']*';",
            f"const EAS_PROJECT_ID = '{eas_project_id}';",
            txt,
        )
        txt = re.sub(r"slug:\s*'[^']+',", f"slug: '{slug}',", txt, count=1)
        txt = re.sub(
            r"backgroundColor:\s*'#[0-9a-fA-F]{6}'",
            f"backgroundColor: '{bg_color}'",
            txt,
        )
        return txt

    if update_file(ui.ROOT / "app.config.ts", patch_app_config, dry_run):
        changed.append("app.config.ts")

    # 3. env.ts
    def patch_env_ts(txt: str) -> str:
        txt = re.sub(
            r"const BUNDLE_IDS = \{[^}]*\} as const;",
            (
                "const BUNDLE_IDS = {\n"
                f"  development: '{bundle_id}.development',\n"
                f"  preview: '{bundle_id}.preview',\n"
                f"  production: '{bundle_id}',\n"
                "} as const;"
            ),
            txt,
            flags=re.S,
        )
        txt = re.sub(
            r"const PACKAGES = \{[^}]*\} as const;",
            (
                "const PACKAGES = {\n"
                f"  development: '{package}.development',\n"
                f"  preview: '{package}.preview',\n"
                f"  production: '{package}',\n"
                "} as const;"
            ),
            txt,
            flags=re.S,
        )
        txt = re.sub(
            r"const SCHEMES = \{[^}]*\} as const;",
            (
                "const SCHEMES = {\n"
                f"  development: '{scheme}',\n"
                f"  preview: '{scheme}.preview',\n"
                f"  production: '{scheme}',\n"
                "} as const;"
            ),
            txt,
            flags=re.S,
        )
        txt = re.sub(
            r"const NAME = '[^']*';",
            f"const NAME = '{name}';",
            txt,
        )
        return txt

    if update_file(ui.ROOT / "env.ts", patch_env_ts, dry_run):
        changed.append("env.ts")

    # 4. .env
    if api_url:
        def patch_dotenv(txt: str) -> str:
            if re.search(r"^EXPO_PUBLIC_API_URL=.*$", txt, re.M):
                return re.sub(
                    r"^EXPO_PUBLIC_API_URL=.*$",
                    f"EXPO_PUBLIC_API_URL={api_url}",
                    txt,
                    flags=re.M,
                )
            return txt.rstrip() + f"\nEXPO_PUBLIC_API_URL={api_url}\n"

        if update_file(ui.ROOT / ".env", patch_dotenv, dry_run):
            changed.append(".env")

    # 5. GitHub E2E workflows
    workflows_dir = ui.ROOT / ".github" / "workflows"
    if workflows_dir.exists():
        for wf in sorted(workflows_dir.glob("e2e-*.yml")):
            def patch_wf(txt: str) -> str:
                return re.sub(r"APP_ID=[^\s]+", f"APP_ID={package}.preview", txt)

            if update_file(wf, patch_wf, dry_run):
                changed.append(str(wf.relative_to(ui.ROOT)))

    # 6. Translation files
    en_path = ui.ROOT / "src" / "translations" / "en.json"
    if en_path.exists():
        def patch_en(txt: str) -> str:
            data = json.loads(txt)
            if "onboarding" in data and isinstance(data["onboarding"], dict):
                data["onboarding"]["message"] = f"Welcome to {name}"
            data["welcome"] = f"Welcome to {name}"
            return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

        if update_file(en_path, patch_en, dry_run):
            changed.append("src/translations/en.json")

    ar_path = ui.ROOT / "src" / "translations" / "ar.json"
    if ar_path.exists():
        def patch_ar(txt: str) -> str:
            data = json.loads(txt)
            if "onboarding" in data and isinstance(data["onboarding"], dict):
                data["onboarding"]["message"] = f"مرحبا بكم في {name}"
            return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

        if update_file(ar_path, patch_ar, dry_run):
            changed.append("src/translations/ar.json")

    # 7. Optional cleanup actions
    if cfg.get("remove_cli_docs"):
        for folder in ("cli", "docs"):
            target = ui.ROOT / folder
            if target.exists():
                if not dry_run:
                    rmtree_force(target)
                changed.append(f"removed {folder}/")

    if cfg.get("replace_readme"):
        proj_readme = ui.ROOT / "README-project.md"
        main_readme = ui.ROOT / "README.md"
        if proj_readme.exists():
            if not dry_run:
                shutil.move(str(proj_readme), str(main_readme))
            changed.append("replaced README.md with README-project.md")

    if cfg.get("reset_git"):
        git_dir = ui.ROOT / ".git"
        if not dry_run:
            if git_dir.exists():
                rmtree_force(git_dir)
            if shutil.which("git"):
                subprocess.run(
                    ["git", "init", "-b", "main"],
                    cwd=ui.ROOT,
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        changed.append("reset .git history")

    return changed





CONFIG_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "name": {"type": "string", "description": "App display name"},
        "slug": {"type": "string", "description": "Expo slug and package.json name (kebab-case)"},
        "package": {"type": "string", "description": "Android package name (reverse-DNS)"},
        "bundle_id": {"type": "string", "description": "iOS bundle identifier (reverse-DNS)"},
        "scheme": {"type": "string", "description": "Deep-link URL scheme"},
        "owner": {"type": "string", "description": "Expo account owner or org"},
        "eas_project_id": {"type": "string", "description": "EAS Project ID UUID or empty string"},
        "version": {"type": "string", "description": "Semver app version"},
        "api_url": {"type": "string", "description": "EXPO_PUBLIC_API_URL in .env"},
        "repo_url": {"type": "string", "description": "GitHub repository URL or empty string"},
        "bg_color": {"type": "string", "description": "6-digit hex splash/adaptive icon background"},
        "pm": {"type": "string", "enum": ["pnpm", "npm", "yarn", "bun"]},
        "mode": {"type": "string", "enum": ["dev-build", "expo-go"]},
        "ndk_version": {"type": "string", "description": "Android NDK version or 'auto' to detect valid installed NDK"},
        "reanimated_cxx_dir": {"type": "string", "description": "Short staging dir for react-native-reanimated CMake build (fixes Windows MAX_PATH)"},
        "delete_other_pm_files": {"type": "boolean"},
        "reset_git": {"type": "boolean"},
        "remove_cli_docs": {"type": "boolean"},
        "replace_readme": {"type": "boolean"},
        "install": {"type": "boolean"},
        "verify": {"type": "boolean"},
        "ai_docs": {"type": "string", "enum": ["keep", "init", "bootstrap", "reset"]},
    },
}


