#!/usr/bin/env python3
"""
Interactive project setup script for the Expo SDK 58 React Native Template.

Reconfigures app name, slug, Android package name, iOS bundle identifier,
URL scheme, Expo owner, EAS project ID, API URL, GitHub repository URL,
branding color, and CI/translation files from the terminal.

Usage:
  python3 setup.py
  python3 setup.py --dry-run
  python3 setup.py --name MyApp --package com.acme.myapp --owner acme --yes
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional

ROOT = Path(__file__).resolve().parent

USE_COLOR = (
    sys.stdout.isatty()
    and os.environ.get("NO_COLOR") is None
    and os.environ.get("TERM") != "dumb"
)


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
    env_ts = ROOT / "env.ts"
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

    app_cfg = ROOT / "app.config.ts"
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

    pkg_json = ROOT / "package.json"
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

    dotenv = ROOT / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            if line.startswith("EXPO_PUBLIC_API_URL="):
                values["api_url"] = line.split("=", 1)[1].strip()
                break

    return values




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



EXPO_GO_STORAGE_TSX = """import AsyncStorage from '@react-native-async-storage/async-storage';
import * as React from 'react';

type Listener = () => void;

const cache = new Map<string, string>();
const listeners = new Map<string, Set<Listener>>();

function notify(key: string) {
  listeners.get(key)?.forEach(cb => cb());
}

function subscribe(key: string, listener: Listener) {
  if (!listeners.has(key)) {
    listeners.set(key, new Set());
  }
  listeners.get(key)!.add(listener);
  return () => {
    listeners.get(key)?.delete(listener);
  };
}

// Hydrate cache on startup so synchronous reads match MMKV behavior once loaded
void AsyncStorage.getAllKeys().then(async (keys) => {
  if (!keys.length) {
    return;
  }
  const entries = await AsyncStorage.multiGet(keys);
  for (const [k, v] of entries) {
    if (v !== null) {
      cache.set(k, v);
      notify(k);
    }
  }
});

export const storage = {
  getString(key: string): string | undefined {
    return cache.get(key);
  },
  getBoolean(key: string): boolean | undefined {
    const raw = cache.get(key);
    if (raw === undefined) {
      return undefined;
    }
    return raw === 'true';
  },
  set(key: string, value: string | boolean | number) {
    const str = String(value);
    cache.set(key, str);
    notify(key);
    void AsyncStorage.setItem(key, str);
  },
  remove(key: string) {
    cache.delete(key);
    notify(key);
    void AsyncStorage.removeItem(key);
  },
  delete(key: string) {
    this.remove(key);
  },
};

export function useStorageString(key: string, _storage?: typeof storage) {
  const value = React.useSyncExternalStore(
    cb => subscribe(key, cb),
    () => storage.getString(key),
    () => undefined,
  );
  const setValue = React.useCallback(
    (next: string | undefined) => {
      if (next === undefined) {
        storage.remove(key);
      }
      else {
        storage.set(key, next);
      }
    },
    [key],
  );
  return [value, setValue] as const;
}

export function useStorageBoolean(key: string, _storage?: typeof storage) {
  const value = React.useSyncExternalStore(
    cb => subscribe(key, cb),
    () => storage.getBoolean(key),
    () => undefined,
  );
  const setValue = React.useCallback(
    (next: boolean | undefined) => {
      if (next === undefined) {
        storage.remove(key);
      }
      else {
        storage.set(key, next);
      }
    },
    [key],
  );
  return [value, setValue] as const;
}

export function getItem<T>(key: string): T | null {
  const value = storage.getString(key);
  return value ? JSON.parse(value) || null : null;
}

export async function setItem<T>(key: string, value: T) {
  storage.set(key, JSON.stringify(value));
}

export async function removeItem(key: string) {
  storage.remove(key);
}
"""

DEV_BUILD_STORAGE_TSX = """import { createMMKV } from 'react-native-mmkv';

export const storage = createMMKV();

export function getItem<T>(key: string): T | null {
  const value = storage.getString(key);
  return value ? JSON.parse(value) || null : null;
}

export async function setItem<T>(key: string, value: T) {
  storage.set(key, JSON.stringify(value));
}

export async function removeItem(key: string) {
  storage.remove(key);
}
"""


def apply_runtime_mode(mode: str, dry_run: bool) -> list[str]:
    """Switch storage layer between Development Build (MMKV) and Expo Go (AsyncStorage)."""
    changed: list[str] = []
    pkg_path = ROOT / "package.json"
    storage_path = ROOT / "src" / "lib" / "storage.tsx"
    jest_setup_path = ROOT / "jest-setup.ts"
    hook_files = [
        (ROOT / "src" / "lib" / "hooks" / "use-is-first-time.tsx", "useMMKVBoolean", "useStorageBoolean"),
        (ROOT / "src" / "lib" / "hooks" / "use-selected-theme.tsx", "useMMKVString", "useStorageString"),
        (ROOT / "src" / "lib" / "i18n" / "utils.tsx", "useMMKVString", "useStorageString"),
    ]

    if mode == "expo-go":
        if pkg_path.exists():
            data = json.loads(pkg_path.read_text(encoding="utf-8"))
            deps = data.get("dependencies", {})
            deps.pop("react-native-mmkv", None)
            deps.pop("react-native-nitro-modules", None)
            deps["@react-native-async-storage/async-storage"] = "2.2.0"
            data["dependencies"] = dict(sorted(deps.items()))
            if not dry_run:
                pkg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            changed.append("package.json (swapped MMKV -> AsyncStorage for Expo Go)")

        if storage_path.exists():
            if not dry_run:
                storage_path.write_text(EXPO_GO_STORAGE_TSX, encoding="utf-8")
            changed.append("src/lib/storage.tsx (Expo Go AsyncStorage adapter)")

        for fpath, old_hook, new_hook in hook_files:
            if fpath.exists():
                def _swap_to_expo_go(src: str, _old: str = old_hook, _new: str = new_hook) -> str:
                    src = src.replace(f"import {{ {_old} }} from 'react-native-mmkv';\n", "")
                    if _new not in src:
                        src = src.replace(
                            "import { storage } from '../storage';",
                            f"import {{ storage, {_new} }} from '../storage';",
                        )
                    src = src.replace(_old, _new)
                    return src

                if update_file(fpath, _swap_to_expo_go, dry_run):
                    changed.append(str(fpath.relative_to(ROOT)))

        if jest_setup_path.exists():
            def _mock_async(src: str) -> str:
                if "@react-native-async-storage/async-storage" in src:
                    return src
                return src + """
// Mock AsyncStorage for Expo Go mode
jest.mock('@react-native-async-storage/async-storage', () => ({
  __esModule: true,
  default: {
    getItem: jest.fn(async () => null),
    setItem: jest.fn(async () => undefined),
    removeItem: jest.fn(async () => undefined),
    getAllKeys: jest.fn(async () => []),
    multiGet: jest.fn(async () => []),
  },
}));
"""
            if update_file(jest_setup_path, _mock_async, dry_run):
                changed.append("jest-setup.ts (added AsyncStorage mock)")

    elif mode == "dev-build":
        if pkg_path.exists():
            data = json.loads(pkg_path.read_text(encoding="utf-8"))
            deps = data.get("dependencies", {})
            deps.pop("@react-native-async-storage/async-storage", None)
            deps["react-native-mmkv"] = "~4.3.2"
            deps["react-native-nitro-modules"] = "^0.37.2"
            data["dependencies"] = dict(sorted(deps.items()))
            if not dry_run:
                pkg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            changed.append("package.json (restored MMKV for Development Build)")

        if storage_path.exists():
            current_s = storage_path.read_text(encoding="utf-8")
            if "createMMKV" not in current_s:
                if not dry_run:
                    storage_path.write_text(DEV_BUILD_STORAGE_TSX, encoding="utf-8")
                changed.append("src/lib/storage.tsx (restored MMKV)")

        for fpath, old_hook, new_hook in hook_files:
            if fpath.exists():
                def _swap_to_dev(src: str, _old: str = old_hook, _new: str = new_hook) -> str:
                    if _new not in src:
                        return src
                    src = src.replace(
                        f"import {{ storage, {_new} }} from '../storage';",
                        f"import {{ {_old} }} from 'react-native-mmkv';\nimport {{ storage }} from '../storage';",
                    )
                    src = src.replace(_new, _old)
                    return src

                if update_file(fpath, _swap_to_dev, dry_run):
                    changed.append(str(fpath.relative_to(ROOT)))

    return changed



PM_CONFIG = {
    "pnpm": {
        "package_manager_field": "pnpm@10.12.3",
        "only_allow": "npx only-allow pnpm",
        "install_cmd": "pnpm install",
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
    pkg_path = ROOT / "package.json"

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
        fpath = ROOT / rel_name
        if not fpath.exists():
            if not dry_run:
                fpath.write_text(content, encoding="utf-8")
            changed.append(f"created {rel_name}")

    # Optionally delete files belonging to other package managers
    if delete_others:
        for rel_name in sorted(ALL_PM_FILES - keep_files):
            fpath = ROOT / rel_name
            if fpath.exists():
                if not dry_run:
                    fpath.unlink()
                changed.append(f"removed {rel_name}")

    return changed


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
    pkg_path = ROOT / "package.json"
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

    if update_file(ROOT / "app.config.ts", patch_app_config, dry_run):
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

    if update_file(ROOT / "env.ts", patch_env_ts, dry_run):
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

        if update_file(ROOT / ".env", patch_dotenv, dry_run):
            changed.append(".env")

    # 5. GitHub E2E workflows
    workflows_dir = ROOT / ".github" / "workflows"
    if workflows_dir.exists():
        for wf in sorted(workflows_dir.glob("e2e-*.yml")):
            def patch_wf(txt: str) -> str:
                return re.sub(r"APP_ID=[^\s]+", f"APP_ID={package}.preview", txt)

            if update_file(wf, patch_wf, dry_run):
                changed.append(str(wf.relative_to(ROOT)))

    # 6. Translation files
    en_path = ROOT / "src" / "translations" / "en.json"
    if en_path.exists():
        def patch_en(txt: str) -> str:
            data = json.loads(txt)
            if "onboarding" in data and isinstance(data["onboarding"], dict):
                data["onboarding"]["message"] = f"Welcome to {name}"
            data["welcome"] = f"Welcome to {name}"
            return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

        if update_file(en_path, patch_en, dry_run):
            changed.append("src/translations/en.json")

    ar_path = ROOT / "src" / "translations" / "ar.json"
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
            target = ROOT / folder
            if target.exists():
                if not dry_run:
                    rmtree_force(target)
                changed.append(f"removed {folder}/")

    if cfg.get("replace_readme"):
        proj_readme = ROOT / "README-project.md"
        main_readme = ROOT / "README.md"
        if proj_readme.exists():
            if not dry_run:
                shutil.move(str(proj_readme), str(main_readme))
            changed.append("replaced README.md with README-project.md")

    if cfg.get("reset_git"):
        git_dir = ROOT / ".git"
        if not dry_run:
            if git_dir.exists():
                rmtree_force(git_dir)
            if shutil.which("git"):
                subprocess.run(
                    ["git", "init", "-b", "main"],
                    cwd=ROOT,
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        changed.append("reset .git history")

    return changed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Interactively configure this Expo SDK 58 React Native template."
    )
    parser.add_argument("--name", help="App display name (e.g. MyAwesomeApp)")
    parser.add_argument("--slug", help="Expo slug & package.json name (kebab-case)")
    parser.add_argument("--package", help="Android package name (e.g. com.acme.myapp)")
    parser.add_argument("--bundle-id", help="iOS bundle identifier (defaults to Android package)")
    parser.add_argument("--scheme", help="URL scheme for deep linking")
    parser.add_argument("--owner", help="Expo account owner / organization")
    parser.add_argument("--eas-project-id", help="EAS Project ID UUID (empty to clear)")
    parser.add_argument("--version", help="Initial app version (semver, e.g. 1.0.0)")
    parser.add_argument("--api-url", help="EXPO_PUBLIC_API_URL for .env")
    parser.add_argument("--repo-url", help="GitHub repository URL (empty to remove)")
    parser.add_argument("--bg-color", help="Splash & adaptive icon background hex color")
    parser.add_argument("--reset-git", action="store_true", help="Reset .git history and run git init")
    parser.add_argument("--remove-cli-docs", action="store_true", help="Remove template cli/ and docs/ folders")
    parser.add_argument("--replace-readme", action="store_true", help="Replace README.md with README-project.md")
    parser.add_argument("--pm", choices=["pnpm", "npm", "yarn", "bun"], help="Preferred package manager")
    parser.add_argument("--delete-other-pm-files", action="store_true", help="Remove lockfiles/configs for other package managers")
    parser.add_argument("--mode", choices=["dev-build", "expo-go"], help="Runtime mode: dev-build (MMKV, default) or expo-go (AsyncStorage)")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files")
    parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    current = detect_current_values()

    print()
    print(bold(cyan("╔══════════════════════════════════════════════════════╗")))
    print(bold(cyan("║   React Native (Expo SDK 58) Template Setup Wizard   ║")))
    print(bold(cyan("╚══════════════════════════════════════════════════════╝")))
    print(dim("Press Enter to accept the default shown in brackets.\n"))

    interactive = not args.yes

    if args.name is not None:
        name = args.name
    elif interactive:
        name = prompt("App display name", current["name"])
    else:
        name = current["name"]

    default_slug = slugify(name)
    if args.slug is not None:
        slug = args.slug
    elif interactive:
        slug = prompt("Expo slug / package.json name", default_slug, validate_slug)
    else:
        slug = default_slug

    default_pkg = f"com.example.{re.sub(r'[^a-z0-9]', '', slug)}"
    if args.package is not None:
        package = args.package
    elif interactive:
        package = prompt("Android package name", default_pkg, validate_package_id)
    else:
        package = default_pkg

    if args.bundle_id is not None:
        bundle_id = args.bundle_id
    elif interactive:
        bundle_id = prompt("iOS bundle identifier", package, validate_package_id)
    else:
        bundle_id = package

    default_scheme = schemify(name)
    if args.scheme is not None:
        scheme = args.scheme
    elif interactive:
        scheme = prompt("Deep-link URL scheme", default_scheme, validate_scheme)
    else:
        scheme = default_scheme

    if args.owner is not None:
        owner = args.owner
    elif interactive:
        owner = prompt("Expo account owner (username or org)", "", allow_empty=True)
    else:
        owner = current["owner"]

    if args.eas_project_id is not None:
        eas_project_id = args.eas_project_id
    elif interactive:
        eas_project_id = prompt(
            "EAS Project ID (leave blank to run `eas init` later)",
            "",
            validate_uuid_or_empty,
            allow_empty=True,
        )
    else:
        eas_project_id = ""

    if args.version is not None:
        version = args.version
    elif interactive:
        version = prompt("Initial app version", "1.0.0", validate_semver)
    else:
        version = "1.0.0"

    if args.api_url is not None:
        api_url = args.api_url
    elif interactive:
        api_url = prompt(
            "API base URL (.env EXPO_PUBLIC_API_URL)",
            current["api_url"],
            validate_url_or_empty,
            allow_empty=True,
        )
    else:
        api_url = current["api_url"]

    if args.repo_url is not None:
        repo_url = args.repo_url
    elif interactive:
        repo_url = prompt(
            "GitHub repository URL (optional)",
            "",
            validate_url_or_empty,
            allow_empty=True,
        )
    else:
        repo_url = ""

    if args.bg_color is not None:
        bg_color = args.bg_color
    elif interactive:
        bg_color = prompt(
            "Splash & Android adaptive icon background color",
            current["bg_color"],
            validate_hex_color,
        )
    else:
        bg_color = current["bg_color"]

    # Validate any CLI-supplied values
    for field_name, val, fn in [
        ("--slug", slug, validate_slug),
        ("--package", package, validate_package_id),
        ("--bundle-id", bundle_id, validate_package_id),
        ("--scheme", scheme, validate_scheme),
        ("--eas-project-id", eas_project_id, validate_uuid_or_empty),
        ("--version", version, validate_semver),
        ("--api-url", api_url, validate_url_or_empty),
        ("--repo-url", repo_url, validate_url_or_empty),
        ("--bg-color", bg_color, validate_hex_color),
    ]:
        err = fn(val)
        if err:
            print(red(f"Invalid {field_name}: {err}"))
            sys.exit(1)



    pm_map = {"1": "pnpm", "2": "npm", "3": "yarn", "4": "bun"}
    if args.pm is not None:
        pm = args.pm
    elif interactive:
        print()
        print(bold("Preferred package manager:"))
        print(f"  {cyan('1')} pnpm {dim('[default — fastest with strict lockfile]')}")
        print(f"  {cyan('2')} npm  {dim('(built into Node.js)')}")
        print(f"  {cyan('3')} yarn {dim('(Berry config with nodeLinker: node-modules)')}")
        print(f"  {cyan('4')} bun  {dim('(ultra-fast runtime & package manager)')}")
        pm_choice = prompt("Choose package manager (1-4)", "1")
        pm = pm_map.get(pm_choice.strip(), "pnpm")
    else:
        pm = "pnpm"

    if args.delete_other_pm_files:
        delete_other_pm = True
    elif interactive:
        delete_other_pm = prompt_bool(
            f"Delete config/lock files for package managers other than {pm}?",
            False,
        )
    else:
        delete_other_pm = False

    if args.mode is not None:
        runtime_mode = args.mode
    elif interactive:
        print()
        print(bold("Runtime mode:"))
        print(f"  {cyan('1')} Development Build {dim('(MMKV + Nitro — fastest, full native support) [default]')}")
        print(f"  {cyan('2')} Expo Go           {dim('(AsyncStorage adapter — instant preview, no native rebuild)')}")
        choice = prompt("Choose runtime mode (1 or 2)", "1")
        runtime_mode = "expo-go" if choice.strip() == "2" else "dev-build"
    else:
        runtime_mode = "dev-build"

    if interactive:
        print()
        print(bold("Optional template cleanup:"))
        reset_git = args.reset_git or prompt_bool("Reset .git history and initialize a fresh repo?", False)
        remove_cli_docs = args.remove_cli_docs or prompt_bool("Remove template cli/ and docs/ directories?", False)
        replace_readme = args.replace_readme or prompt_bool("Replace README.md with README-project.md?", False)
    else:
        reset_git = args.reset_git
        remove_cli_docs = args.remove_cli_docs
        replace_readme = args.replace_readme

    cfg: dict[str, object] = {
        "name": name,
        "slug": slug,
        "package": package,
        "bundle_id": bundle_id,
        "scheme": scheme,
        "owner": owner,
        "eas_project_id": eas_project_id,
        "version": version,
        "api_url": api_url,
        "repo_url": repo_url,
        "bg_color": bg_color,
        "mode": runtime_mode,
        "pm": pm,
        "delete_other_pm": delete_other_pm,
        "reset_git": reset_git,
        "remove_cli_docs": remove_cli_docs,
        "replace_readme": replace_readme,
    }

    print()
    print(bold("Summary of changes:"))
    rows = [
        ("App Name", name),
        ("Slug / pkg name", slug),
        ("Android Package", f"{package} (.development / .preview)"),
        ("iOS Bundle ID", f"{bundle_id} (.development / .preview)"),
        ("URL Scheme", f"{scheme} ({scheme}.preview)"),
        ("Expo Owner", owner or "(empty)"),
        ("EAS Project ID", eas_project_id or "(empty — run `eas init` later)"),
        ("Version", version),
        ("API URL", api_url or "(unchanged)"),
        ("Repo URL", repo_url or "(removed)"),
        ("Package Manager", f"{pm} (delete others: {'Yes' if delete_other_pm else 'No'})"),
        ("Runtime Mode", "Auto (Expo Go: AsyncStorage | Native/Prod: MMKV)"),
        ("Brand BG Color", bg_color),
        ("Reset Git", "Yes" if reset_git else "No"),
        ("Remove cli/ & docs/", "Yes" if remove_cli_docs else "No"),
        ("Swap README.md", "Yes" if replace_readme else "No"),
    ]
    for k, v in rows:
        print(f"  {cyan(k.ljust(20))} {v}")
    print()

    if args.dry_run:
        changed = apply_config(cfg, dry_run=True)
        changed.extend(apply_runtime_mode(str(cfg["mode"]), dry_run=True))
        changed.extend(apply_package_manager(str(cfg["pm"]), bool(cfg["delete_other_pm"]), dry_run=True))
        print(yellow("DRY RUN — no files were modified."))
        print("Would update:")
        for item in changed:
            print(f"  • {item}")
        return

    if not args.yes and not prompt_bool("Apply these changes?", True):
        print(yellow("Aborted — no files were modified."))
        return

    changed = apply_config(cfg, dry_run=False)
    changed.extend(apply_runtime_mode(str(cfg["mode"]), dry_run=False))
    changed.extend(apply_package_manager(str(cfg["pm"]), bool(cfg["delete_other_pm"]), dry_run=False))
    print()
    print(green("✓ Setup complete!"))
    if changed:
        print(bold("Updated:"))
        for item in changed:
            print(f"  {green('•')} {item}")
    else:
        print(dim("No files needed modification."))

    print()
    print(bold("Next steps:"))
    pm_info = PM_CONFIG[str(cfg["pm"])]
    install_cmd = pm_info["install_cmd"]
    prebuild_cmd = f"{pm_info['run_prefix']}prebuild:development"
    start_cmd = f"{pm_info['run_prefix']}start"
    print(f"  1. {cyan(install_cmd.ljust(32))} {dim('# requires Node >= 22.13.0')}")
    if not eas_project_id:
        print(f"  2. {cyan('npx eas-cli init'.ljust(32))} {dim('# link your EAS project ID')}")
    print(f"  {'3' if not eas_project_id else '2'}. {cyan(prebuild_cmd.ljust(32))} {dim('# optional: native dev build (Expo Go works directly!)')}")
    print(f"  {'4' if not eas_project_id else '3'}. {cyan(start_cmd.ljust(32))} {dim('# start Metro bundler')}")
    print()


if __name__ == "__main__":
    main()
