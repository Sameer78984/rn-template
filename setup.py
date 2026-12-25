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

export type StorageAdapter = {
  getString: (key: string) => string | undefined;
  getBoolean: (key: string) => boolean | undefined;
  set: (key: string, value: string | boolean | number) => void;
  remove: (key: string) => void;
  delete: (key: string) => void;
};

const listeners = new Map<string, Set<Listener>>();
const cache = new Map<string, string>();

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

// Hydrate in-memory cache on startup for synchronous reads in Expo Go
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

/** True when using native MMKV (false in Expo Go mode). */
export const isUsingMMKV = false;

/** Pure AsyncStorage + in-memory cache adapter for Expo Go (managed by setup.py). */
export const storage: StorageAdapter = {
  getString(key: string) {
    return cache.get(key);
  },
  getBoolean(key: string) {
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

export function useStorageString(key: string, _storage?: StorageAdapter) {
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

export function useStorageBoolean(key: string, _storage?: StorageAdapter) {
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

DEV_BUILD_STORAGE_TSX = """import * as React from 'react';
import { createMMKV } from 'react-native-mmkv';

type Listener = () => void;

export type StorageAdapter = {
  getString: (key: string) => string | undefined;
  getBoolean: (key: string) => boolean | undefined;
  set: (key: string, value: string | boolean | number) => void;
  remove: (key: string) => void;
  delete: (key: string) => void;
};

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

const mmkv = createMMKV();

/** True when using native MMKV (dev builds, preview, and production). */
export const isUsingMMKV = true;

/** Pure native MMKV storage engine (managed by setup.py). */
export const storage: StorageAdapter = {
  getString: (key: string) => mmkv.getString(key),
  getBoolean: (key: string) => mmkv.getBoolean(key),
  set: (key: string, value: string | boolean | number) => {
    mmkv.set(key, value);
    notify(key);
  },
  remove: (key: string) => {
    if (typeof mmkv.remove === 'function') {
      mmkv.remove(key);
    }
    else {
      (mmkv as { delete?: (k: string) => void }).delete?.(key);
    }
    notify(key);
  },
  delete: (key: string) => {
    if (typeof mmkv.remove === 'function') {
      mmkv.remove(key);
    }
    else {
      (mmkv as { delete?: (k: string) => void }).delete?.(key);
    }
    notify(key);
  },
};

export function useStorageString(key: string, _storage?: StorageAdapter) {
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

export function useStorageBoolean(key: string, _storage?: StorageAdapter) {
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

MMKV_JEST_MOCK_BLOCK = """// BEGIN rn-template:storage-mock (dev-build)
jest.mock('react-native-mmkv', () => ({
  MMKV: jest.fn(() => ({
    set: jest.fn(),
    getString: jest.fn(),
    getNumber: jest.fn(),
    getBoolean: jest.fn(),
    remove: jest.fn(),
    delete: jest.fn(),
    clearAll: jest.fn(),
    getAllKeys: jest.fn(() => []),
  })),
  useMMKVString: jest.fn((_key: string) => [undefined, jest.fn()]),
  useMMKVNumber: jest.fn((_key: string) => [undefined, jest.fn()]),
  useMMKVBoolean: jest.fn((_key: string) => [undefined, jest.fn()]),
  useMMKVObject: jest.fn((_key: string) => [undefined, jest.fn()]),
  createMMKV: jest.fn(() => ({
    set: jest.fn(),
    getString: jest.fn(),
    getNumber: jest.fn(),
    getBoolean: jest.fn(),
    remove: jest.fn(),
    delete: jest.fn(),
    clearAll: jest.fn(),
    getAllKeys: jest.fn(() => []),
  })),
}));
// END rn-template:storage-mock
"""

ASYNC_STORAGE_JEST_MOCK_BLOCK = """// BEGIN rn-template:storage-mock (expo-go)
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
// END rn-template:storage-mock
"""


def _sync_jest_storage_mock(jest_setup_path: Path, mode: str, dry_run: bool) -> bool:
    """Keep only the active mode's storage mock in jest-setup.ts (idempotent)."""
    if not jest_setup_path.exists():
        return False
    target_block = ASYNC_STORAGE_JEST_MOCK_BLOCK if mode == "expo-go" else MMKV_JEST_MOCK_BLOCK

    def _transform(src: str) -> str:
        # Remove marked block if present
        cleaned = re.sub(
            r"\n*// BEGIN rn-template:storage-mock.*?// END rn-template:storage-mock\n*",
            "\n\n",
            src,
            flags=re.S,
        )
        # Also remove any legacy unmarked mocks from older template copies
        cleaned = re.sub(
            r"\n*// Mock react-native-mmkv\njest\.mock\('react-native-mmkv', \(\) => \(\{.*?\}\)\);\n*",
            "\n\n",
            cleaned,
            flags=re.S,
        )
        cleaned = re.sub(
            r"\n*// Mock AsyncStorage[^\n]*\njest\.mock\('@react-native-async-storage/async-storage', \(\) => \(\{.*?\}\)\);\n*",
            "\n\n",
            cleaned,
            flags=re.S,
        )
        return cleaned.rstrip() + "\n\n" + target_block

    return update_file(jest_setup_path, _transform, dry_run)


def _normalize_storage_hooks(dry_run: bool) -> list[str]:
    """Ensure hook files use the unified useStorage* API from ../storage (handles legacy clones)."""
    changed: list[str] = []
    hook_files = [
        (ROOT / "src" / "lib" / "hooks" / "use-is-first-time.tsx", "useMMKVBoolean", "useStorageBoolean"),
        (ROOT / "src" / "lib" / "hooks" / "use-selected-theme.tsx", "useMMKVString", "useStorageString"),
        (ROOT / "src" / "lib" / "i18n" / "utils.tsx", "useMMKVString", "useStorageString"),
    ]
    for fpath, old_hook, new_hook in hook_files:
        if not fpath.exists():
            continue

        def _migrate(src: str, _old: str = old_hook, _new: str = new_hook) -> str:
            if _old not in src:
                return src
            src = re.sub(
                rf"import \{{[^}}]*\b{_old}\b[^}}]*\}} from 'react-native-mmkv';\n?",
                "",
                src,
            )
            if _new not in src:
                src = src.replace(
                    "import { storage } from '../storage';",
                    f"import {{ storage, {_new} }} from '../storage';",
                )
            src = src.replace(_old, _new)
            return src

        if update_file(fpath, _migrate, dry_run):
            changed.append(f"{fpath.relative_to(ROOT)} (migrated {old_hook} -> {new_hook})")
    return changed


def apply_runtime_mode(mode: str, dry_run: bool, remove_inactive: bool = True) -> list[str]:
    """Dynamically swap storage layer so ONLY the active backend exists (zero unused requires)."""
    changed: list[str] = []
    pkg_path = ROOT / "package.json"
    storage_path = ROOT / "src" / "lib" / "storage.tsx"
    jest_setup_path = ROOT / "jest-setup.ts"

    if mode == "expo-go":
        if pkg_path.exists():
            raw = pkg_path.read_text(encoding="utf-8")
            data = json.loads(raw)
            deps = data.get("dependencies", {})
            if remove_inactive:
                deps.pop("react-native-mmkv", None)
                deps.pop("react-native-nitro-modules", None)
            deps["@react-native-async-storage/async-storage"] = "2.2.0"
            data["dependencies"] = dict(sorted(deps.items()))
            new_raw = json.dumps(data, indent=2) + "\n"
            if new_raw != raw:
                if not dry_run:
                    pkg_path.write_text(new_raw, encoding="utf-8")
                changed.append("package.json (Expo Go: AsyncStorage only, removed MMKV & Nitro)")

        if storage_path.exists():
            current_s = storage_path.read_text(encoding="utf-8")
            if current_s != EXPO_GO_STORAGE_TSX:
                if not dry_run:
                    storage_path.write_text(EXPO_GO_STORAGE_TSX, encoding="utf-8")
                changed.append("src/lib/storage.tsx (pure AsyncStorage adapter — MMKV removed)")

        changed.extend(_normalize_storage_hooks(dry_run))
        if _sync_jest_storage_mock(jest_setup_path, "expo-go", dry_run):
            changed.append("jest-setup.ts (swapped to AsyncStorage mock only)")

    elif mode == "dev-build":
        if pkg_path.exists():
            raw = pkg_path.read_text(encoding="utf-8")
            data = json.loads(raw)
            deps = data.get("dependencies", {})
            if remove_inactive:
                deps.pop("@react-native-async-storage/async-storage", None)
            deps["react-native-mmkv"] = "~4.3.2"
            deps["react-native-nitro-modules"] = "^0.37.2"
            data["dependencies"] = dict(sorted(deps.items()))
            new_raw = json.dumps(data, indent=2) + "\n"
            if new_raw != raw:
                if not dry_run:
                    pkg_path.write_text(new_raw, encoding="utf-8")
                changed.append("package.json (dev-build: MMKV + Nitro only, removed AsyncStorage)")

        if storage_path.exists():
            current_s = storage_path.read_text(encoding="utf-8")
            if current_s != DEV_BUILD_STORAGE_TSX:
                if not dry_run:
                    storage_path.write_text(DEV_BUILD_STORAGE_TSX, encoding="utf-8")
                changed.append("src/lib/storage.tsx (pure MMKV adapter — AsyncStorage removed)")

        changed.extend(_normalize_storage_hooks(dry_run))
        if _sync_jest_storage_mock(jest_setup_path, "dev-build", dry_run):
            changed.append("jest-setup.ts (swapped to MMKV mock only)")

    return changed


def _mode_required_packages(mode: str) -> list[str]:
    if mode == "expo-go":
        return ["@react-native-async-storage/async-storage"]
    return ["react-native-mmkv", "react-native-nitro-modules"]


def missing_mode_packages(mode: str) -> list[str]:
    """Return required packages for `mode` that are absent from node_modules/."""
    nm_dir = ROOT / "node_modules"
    if not nm_dir.exists():
        return _mode_required_packages(mode)
    missing: list[str] = []
    for pkg in _mode_required_packages(mode):
        pkg_path = nm_dir / Path(*pkg.split("/"))
        if not pkg_path.exists():
            missing.append(pkg)
    return missing


def _mode_package_specs(mode: str) -> tuple[list[str], list[str]]:
    """Return (packages_to_add_with_versions, packages_to_remove) for `mode`."""
    if mode == "expo-go":
        return (
            ["@react-native-async-storage/async-storage@2.2.0"],
            ["react-native-mmkv", "react-native-nitro-modules"],
        )
    return (
        ["react-native-mmkv@~4.3.2", "react-native-nitro-modules@^0.37.2"],
        ["@react-native-async-storage/async-storage"],
    )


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


def sync_mode_dependencies(
    mode: str,
    pm: str,
    dry_run: bool,
    previous_remove_pkgs: Optional[list[str]] = None,
    remove_inactive: bool = True,
) -> dict[str, object]:
    """Remove inactive storage packages and add active ones with the picked package manager."""
    resolved_pm = pm if pm in PM_CONFIG else detect_current_pm()
    if resolved_pm not in PM_CONFIG:
        resolved_pm = "pnpm"
    pm_info = PM_CONFIG[resolved_pm]
    add_specs, remove_candidates = _mode_package_specs(mode)
    remove_pkgs = (
        (
            [pkg for pkg in remove_candidates if pkg in previous_remove_pkgs]
            if previous_remove_pkgs is not None
            else _installed_in_project(remove_candidates)
        )
        if remove_inactive
        else []
    )
    add_cmd = [*pm_info["add_cmd"].split(), *add_specs]
    remove_cmd = [*pm_info["remove_cmd"].split(), *remove_pkgs] if remove_pkgs else []
    add_str = " ".join(add_cmd)
    remove_str = " ".join(remove_cmd)
    combined_cmd = f"{remove_str} && {add_str}" if remove_str else add_str

    if dry_run:
        return {
            "step": "mode_sync",
            "command": combined_cmd,
            "remove_command": remove_str,
            "add_command": add_str,
            "ok": True,
            "dry_run": True,
            "missing_packages": missing_mode_packages(mode),
        }

    steps: list[dict[str, object]] = []
    warnings: list[str] = []

    if remove_cmd:
        rem_res = run_step(remove_cmd, "remove")
        steps.append(rem_res)
        if not rem_res["ok"]:
            if rem_res.get("returncode") == 127:
                rem_res["command"] = combined_cmd
                rem_res["steps"] = steps
                return rem_res
            err_line = str(rem_res.get("stderr_tail", "")).strip().splitlines()
            warnings.append(
                f"`{remove_str}` exited with {rem_res.get('returncode')}"
                + (f" ({err_line[-1]})" if err_line else "")
                + " — continuing to install active packages."
            )

    add_res = run_step(add_cmd, "add")
    steps.append(add_res)
    missing_after = missing_mode_packages(mode)
    if add_res["ok"] and missing_after:
        warnings.append(
            f"Install finished, but expected package(s) still missing in node_modules: "
            f"{', '.join(missing_after)}. Try deleting node_modules and running `{pm_info['install_cmd']}`."
        )

    result: dict[str, object] = {
        "step": "mode_sync",
        "command": combined_cmd,
        "remove_command": remove_str,
        "add_command": add_str,
        "ok": bool(add_res["ok"]),
        "returncode": add_res.get("returncode", 0),
        "stdout_tail": add_res.get("stdout_tail", ""),
        "stderr_tail": add_res.get("stderr_tail", ""),
        "steps": steps,
        "missing_packages": missing_after,
    }
    if warnings:
        result["warning"] = " | ".join(warnings)
    return result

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



AUTH_PROVIDER_CUSTOM_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';

import { getToken, removeToken, setToken } from './utils';

const API_URL = process.env.EXPO_PUBLIC_API_URL ?? '';

/**
 * Custom REST / JWT auth adapter (managed by setup.py).
 * Switch providers anytime with: `python3 setup.py` -> Category 10 (Auth Provider)
 * or `python3 setup.py --auth <supabase|firebase|clerk|custom>`.
 */
export const authProvider: AuthAdapter = {
  provider: 'custom',

  async signIn({ email, password }: AuthCredentials): Promise<AuthSession> {
    if (!API_URL) {
      throw new Error('EXPO_PUBLIC_API_URL is not configured in .env');
    }
    const res = await fetch(`${API_URL.replace(/\/$/, '')}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      throw new Error(`Sign-in failed (${res.status})`);
    }
    const data = await res.json();
    const session: AuthSession = {
      accessToken: data.accessToken ?? data.token,
      refreshToken: data.refreshToken ?? null,
      user: {
        id: String(data.user?.id ?? ''),
        email: data.user?.email ?? email,
        displayName: data.user?.name ?? null,
      },
    };
    await setToken({
      access: session.accessToken,
      refresh: session.refreshToken ?? '',
    });
    return session;
  },

  async signUp({ email, password }: AuthCredentials): Promise<AuthSession | null> {
    if (!API_URL) {
      throw new Error('EXPO_PUBLIC_API_URL is not configured in .env');
    }
    const res = await fetch(`${API_URL.replace(/\/$/, '')}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      throw new Error(`Sign-up failed (${res.status})`);
    }
    return null;
  },

  async signOut(): Promise<void> {
    await removeToken();
  },

  async getSession(): Promise<AuthSession | null> {
    const token = getToken();
    if (!token?.access) {
      return null;
    }
    return {
      accessToken: token.access,
      refreshToken: token.refresh,
      user: { id: '', email: null },
    };
  },
};
"""

AUTH_PROVIDER_SUPABASE_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';
import { createClient } from '@supabase/supabase-js';

import { storage } from '@/lib/storage';

const SUPABASE_URL = process.env.EXPO_PUBLIC_SUPABASE_URL ?? '';
const SUPABASE_ANON_KEY = process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY ?? '';

if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
  console.warn(
    '[auth/supabase] Missing EXPO_PUBLIC_SUPABASE_URL or EXPO_PUBLIC_SUPABASE_ANON_KEY in .env',
  );
}

const storageAdapter = {
  getItem: (key: string) => storage.getString(key) ?? null,
  setItem: (key: string, value: string) => storage.set(key, value),
  removeItem: (key: string) => storage.remove(key),
};

export const supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
  auth: {
    storage: storageAdapter,
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: false,
  },
});

export const authProvider: AuthAdapter = {
  provider: 'supabase',

  async signIn({ email, password }: AuthCredentials): Promise<AuthSession> {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password });
    if (error || !data.session) {
      throw error ?? new Error('No Supabase session returned');
    }
    return {
      accessToken: data.session.access_token,
      refreshToken: data.session.refresh_token,
      user: {
        id: data.session.user.id,
        email: data.session.user.email ?? null,
        displayName: (data.session.user.user_metadata?.full_name as string | undefined) ?? null,
      },
    };
  },

  async signUp({ email, password }: AuthCredentials): Promise<AuthSession | null> {
    const { data, error } = await supabase.auth.signUp({ email, password });
    if (error) {
      throw error;
    }
    if (!data.session) {
      return null;
    }
    return {
      accessToken: data.session.access_token,
      refreshToken: data.session.refresh_token,
      user: {
        id: data.session.user.id,
        email: data.session.user.email ?? null,
      },
    };
  },

  async signOut(): Promise<void> {
    const { error } = await supabase.auth.signOut();
    if (error) {
      throw error;
    }
  },

  async getSession(): Promise<AuthSession | null> {
    const { data } = await supabase.auth.getSession();
    const session = data.session;
    if (!session) {
      return null;
    }
    return {
      accessToken: session.access_token,
      refreshToken: session.refresh_token,
      user: {
        id: session.user.id,
        email: session.user.email ?? null,
      },
    };
  },
};
"""

AUTH_PROVIDER_FIREBASE_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';
import { getApps, initializeApp } from 'firebase/app';
import {
  createUserWithEmailAndPassword,
  getAuth,
  signInWithEmailAndPassword,
  signOut as firebaseSignOut,
} from 'firebase/auth';

const firebaseConfig = {
  apiKey: process.env.EXPO_PUBLIC_FIREBASE_API_KEY ?? '',
  authDomain: process.env.EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN ?? '',
  projectId: process.env.EXPO_PUBLIC_FIREBASE_PROJECT_ID ?? '',
  storageBucket: process.env.EXPO_PUBLIC_FIREBASE_STORAGE_BUCKET ?? '',
  messagingSenderId: process.env.EXPO_PUBLIC_FIREBASE_MESSAGING_SENDER_ID ?? '',
  appId: process.env.EXPO_PUBLIC_FIREBASE_APP_ID ?? '',
};

if (!firebaseConfig.apiKey || !firebaseConfig.projectId) {
  console.warn('[auth/firebase] Missing EXPO_PUBLIC_FIREBASE_* config values in .env');
}

export const firebaseApp = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
export const firebaseAuth = getAuth(firebaseApp);

export const authProvider: AuthAdapter = {
  provider: 'firebase',

  async signIn({ email, password }: AuthCredentials): Promise<AuthSession> {
    const cred = await signInWithEmailAndPassword(firebaseAuth, email, password);
    const accessToken = await cred.user.getIdToken();
    return {
      accessToken,
      refreshToken: cred.user.refreshToken,
      user: {
        id: cred.user.uid,
        email: cred.user.email,
        displayName: cred.user.displayName,
      },
    };
  },

  async signUp({ email, password }: AuthCredentials): Promise<AuthSession | null> {
    const cred = await createUserWithEmailAndPassword(firebaseAuth, email, password);
    const accessToken = await cred.user.getIdToken();
    return {
      accessToken,
      refreshToken: cred.user.refreshToken,
      user: {
        id: cred.user.uid,
        email: cred.user.email,
        displayName: cred.user.displayName,
      },
    };
  },

  async signOut(): Promise<void> {
    await firebaseSignOut(firebaseAuth);
  },

  async getSession(): Promise<AuthSession | null> {
    const user = firebaseAuth.currentUser;
    if (!user) {
      return null;
    }
    const accessToken = await user.getIdToken();
    return {
      accessToken,
      refreshToken: user.refreshToken,
      user: {
        id: user.uid,
        email: user.email,
        displayName: user.displayName,
      },
    };
  },
};
"""

AUTH_PROVIDER_CLERK_TS = """import type { AuthAdapter, AuthCredentials, AuthSession } from './types';

import { storage } from '@/lib/storage';

export const CLERK_PUBLISHABLE_KEY = process.env.EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY ?? '';

if (!CLERK_PUBLISHABLE_KEY) {
  console.warn('[auth/clerk] Missing EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY in .env');
}

/**
 * Token cache adapter compatible with <ClerkProvider tokenCache={clerkTokenCache}>.
 * Wrap your root layout (`src/app/_layout.tsx`) with:
 *   import { ClerkProvider } from '@clerk/clerk-expo';
 *   <ClerkProvider publishableKey={CLERK_PUBLISHABLE_KEY} tokenCache={clerkTokenCache}>
 */
export const clerkTokenCache = {
  async getToken(key: string): Promise<string | null> {
    return storage.getString(key) ?? null;
  },
  async saveToken(key: string, value: string): Promise<void> {
    storage.set(key, value);
  },
  async clearToken(key: string): Promise<void> {
    storage.remove(key);
  },
};

/**
 * Clerk uses React hooks (`useSignIn`, `useSignUp`, `useAuth`) inside components.
 * Use those hooks directly with `<ClerkProvider>` and `clerkTokenCache`.
 */
export const authProvider: AuthAdapter = {
  provider: 'clerk',
  async signIn(_credentials: AuthCredentials): Promise<AuthSession> {
    throw new Error('Use Clerk `useSignIn()` hook inside a component wrapped in <ClerkProvider>.');
  },
  async signUp(_credentials: AuthCredentials): Promise<AuthSession | null> {
    throw new Error('Use Clerk `useSignUp()` hook inside a component wrapped in <ClerkProvider>.');
  },
  async signOut(): Promise<void> {
    throw new Error('Use Clerk `useAuth().signOut()` hook inside a component wrapped in <ClerkProvider>.');
  },
  async getSession(): Promise<AuthSession | null> {
    return null;
  },
};
"""

AUTH_PROVIDERS: dict[str, dict[str, object]] = {
    "custom": {
        "label": "Custom REST / JWT (default)",
        "packages": [],
        "env": {
            "EXPO_PUBLIC_API_URL": "https://dummyjson.com/",
        },
        "template": AUTH_PROVIDER_CUSTOM_TS,
    },
    "supabase": {
        "label": "Supabase Auth",
        "packages": ["@supabase/supabase-js"],
        "env": {
            "EXPO_PUBLIC_SUPABASE_URL": "https://YOUR_PROJECT.supabase.co",
            "EXPO_PUBLIC_SUPABASE_ANON_KEY": "your-supabase-anon-key",
        },
        "template": AUTH_PROVIDER_SUPABASE_TS,
    },
    "firebase": {
        "label": "Firebase Auth",
        "packages": ["firebase"],
        "env": {
            "EXPO_PUBLIC_FIREBASE_API_KEY": "your-firebase-api-key",
            "EXPO_PUBLIC_FIREBASE_AUTH_DOMAIN": "your-project.firebaseapp.com",
            "EXPO_PUBLIC_FIREBASE_PROJECT_ID": "your-project-id",
            "EXPO_PUBLIC_FIREBASE_STORAGE_BUCKET": "your-project.appspot.com",
            "EXPO_PUBLIC_FIREBASE_MESSAGING_SENDER_ID": "000000000000",
            "EXPO_PUBLIC_FIREBASE_APP_ID": "1:000000000000:web:xxxxxxxx",
        },
        "template": AUTH_PROVIDER_FIREBASE_TS,
    },
    "clerk": {
        "label": "Clerk Auth (Expo)",
        "packages": ["@clerk/clerk-expo"],
        "env": {
            "EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY": "pk_test_your_publishable_key",
        },
        "template": AUTH_PROVIDER_CLERK_TS,
    },
}


OAUTH_OPTIONS: dict[str, dict[str, str]] = {
    "google": {"label": "Google", "clerk_strategy": "oauth_google", "supabase_provider": "google"},
    "microsoft": {"label": "Microsoft", "clerk_strategy": "oauth_microsoft", "supabase_provider": "azure"},
    "apple": {"label": "Apple", "clerk_strategy": "oauth_apple", "supabase_provider": "apple"},
    "github": {"label": "GitHub", "clerk_strategy": "oauth_github", "supabase_provider": "github"},
}


def parse_oauth_list(raw: str) -> list[str]:
    text = raw.strip().lower()
    if not text or text in ("none", "off", "0"):
        return []
    num_map = {"1": "google", "2": "microsoft", "3": "apple", "4": "github"}
    out: list[str] = []
    for part in re.split(r"[,\s]+", text):
        token = num_map.get(part, part)
        if token in OAUTH_OPTIONS and token not in out:
            out.append(token)
    return out


def render_use_social_auth(provider: str, oauth_providers: list[str]) -> str:
    strategies = [OAUTH_OPTIONS[o]["clerk_strategy"] for o in oauth_providers if o in OAUTH_OPTIONS]
    if not strategies:
        return """import { useState } from 'react';

export type SocialStrategy = never;

export function useSocialAuth() {
  const [loadingStrategy] = useState<string | null>(null);
  const handleSocialAuth = async (_strategy: SocialStrategy) => {};
  return { handleSocialAuth, loadingStrategy };
}

export default useSocialAuth;
"""
    union_type = " | ".join(f"'{s}'" for s in strategies)
    label_cases = "\n".join(
        f"  {OAUTH_OPTIONS[o]['clerk_strategy']}: '{OAUTH_OPTIONS[o]['label']}',"
        for o in oauth_providers if o in OAUTH_OPTIONS
    )

    if provider == "clerk":
        return f"""import {{ useSSO }} from '@clerk/clerk-expo';
import {{ useState }} from 'react';
import {{ Alert }} from 'react-native';

export type SocialStrategy = {union_type};

const PROVIDER_LABELS: Record<SocialStrategy, string> = {{
{label_cases}
}};

export function useSocialAuth() {{
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);
  const {{ startSSOFlow }} = useSSO();

  const handleSocialAuth = async (strategy: SocialStrategy) => {{
    if (loadingStrategy) {{
      return; // guard against concurrent flows
    }}
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {{
      const {{ createdSessionId, setActive }} = await startSSOFlow({{ strategy }});
      if (!createdSessionId || !setActive) {{
        Alert.alert(
          'Sign-in incomplete',
          `${{provider}} sign-in did not complete. Please try again.`,
        );
        return;
      }}
      await setActive({{ session: createdSessionId }});
    }}
    catch (error) {{
      console.error('Error in social auth:', error);
      Alert.alert('Error', `Failed to sign in with ${{provider}}. Please try again.`);
    }}
    finally {{
      setLoadingStrategy(null);
    }}
  }};

  return {{ handleSocialAuth, loadingStrategy }};
}}

export default useSocialAuth;
"""

    if provider == "supabase":
        supa_cases = "\n".join(
            f"  {OAUTH_OPTIONS[o]['clerk_strategy']}: '{OAUTH_OPTIONS[o]['supabase_provider']}',"
            for o in oauth_providers if o in OAUTH_OPTIONS
        )
        return f"""import {{ useState }} from 'react';
import {{ Alert }} from 'react-native';

import {{ supabase }} from './provider';

export type SocialStrategy = {union_type};

const PROVIDER_LABELS: Record<SocialStrategy, string> = {{
{label_cases}
}};

const SUPABASE_PROVIDERS: Record<SocialStrategy, 'google' | 'azure' | 'apple' | 'github'> = {{
{supa_cases}
}};

export function useSocialAuth() {{
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);

  const handleSocialAuth = async (strategy: SocialStrategy) => {{
    if (loadingStrategy) {{
      return;
    }}
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {{
      const {{ error }} = await supabase.auth.signInWithOAuth({{
        provider: SUPABASE_PROVIDERS[strategy],
      }});
      if (error) {{
        throw error;
      }}
    }}
    catch (error) {{
      console.error('Error in Supabase OAuth:', error);
      Alert.alert('Error', `Failed to sign in with ${{provider}}. Please try again.`);
    }}
    finally {{
      setLoadingStrategy(null);
    }}
  }};

  return {{ handleSocialAuth, loadingStrategy }};
}}

export default useSocialAuth;
"""

    return f"""import {{ useState }} from 'react';
import {{ Alert }} from 'react-native';

export type SocialStrategy = {union_type};

const PROVIDER_LABELS: Record<SocialStrategy, string> = {{
{label_cases}
}};

/**
 * OAuth hook (managed by setup.py).
 * Wire your backend / SDK redirect URL here for {', '.join(o.title() for o in oauth_providers)}.
 */
export function useSocialAuth() {{
  const [loadingStrategy, setLoadingStrategy] = useState<SocialStrategy | null>(null);

  const handleSocialAuth = async (strategy: SocialStrategy) => {{
    if (loadingStrategy) {{
      return;
    }}
    setLoadingStrategy(strategy);
    const provider = PROVIDER_LABELS[strategy];
    try {{
      Alert.alert(
        `${{provider}} Sign-In`,
        `Connect ${{provider}} OAuth for {provider} auth inside src/lib/auth/use-social-auth.ts.`,
      );
    }}
    finally {{
      setLoadingStrategy(null);
    }}
  }};

  return {{ handleSocialAuth, loadingStrategy }};
}}

export default useSocialAuth;
"""


def render_login_screen(provider: str, oauth_providers: list[str]) -> str:
    icon_svgs = {
        "google": """<Svg width={20} height={20} viewBox="0 0 24 24">
      <Path fill="#4285F4" d="M23.49 12.27c0-.8-.07-1.58-.2-2.32H12v4.39h6.45c-.28 1.5-1.12 2.77-2.39 3.62v3h3.87c2.26-2.08 3.56-5.15 3.56-8.69z" />
      <Path fill="#34A853" d="M12 24c3.24 0 5.95-1.07 7.93-2.9l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.71-4.95H1.3v3.1C3.27 21.31 7.31 24 12 24z" />
      <Path fill="#FBBC05" d="M5.29 14.3A7.2 7.2 0 0 1 4.91 12c0-.8.14-1.58.38-2.3V6.6H1.3A11.98 11.98 0 0 0 0 12c0 1.94.46 3.77 1.3 5.4l3.99-3.1z" />
      <Path fill="#EA4335" d="M12 4.75c1.76 0 3.34.61 4.58 1.8l3.44-3.44C17.95 1.18 15.24 0 12 0 7.31 0 3.27 2.69 1.3 6.6l3.99 3.1c.94-2.84 3.59-4.95 6.71-4.95z" />
    </Svg>""",
        "microsoft": """<Svg width={18} height={18} viewBox="0 0 21 21">
      <Path fill="#F25022" d="M0 0h10v10H0z" />
      <Path fill="#7FBA00" d="M11 0h10v10H11z" />
      <Path fill="#00A4EF" d="M0 11h10v10H0z" />
      <Path fill="#FFB900" d="M11 11h10v10H11z" />
    </Svg>""",
        "apple": """<Svg width={20} height={20} viewBox="0 0 24 24">
      <Path fill="#FFFFFF" d="M16.36 12.76c-.03-2.55 2.08-3.78 2.17-3.84-1.18-1.73-3.02-1.97-3.68-1.99-1.56-.16-3.05.92-3.84.92-.79 0-2.01-.9-3.31-.88-1.7.03-3.27.99-4.15 2.52-1.77 3.07-.45 7.62 1.27 10.1.84 1.22 1.84 2.58 3.15 2.53 1.26-.05 1.74-.82 3.27-.82 1.53 0 1.96.82 3.29.79 1.36-.03 2.22-1.24 3.05-2.46.96-1.41 1.36-2.77 1.38-2.84-.03-.01-2.57-.99-2.6-3.93zM13.86 5.28c.7-.85 1.17-2.03 1.04-3.21-1.01.04-2.23.67-2.95 1.52-.65.75-1.22 1.95-1.07 3.1 1.13.09 2.28-.57 2.98-1.41z" />
    </Svg>""",
        "github": """<Svg width={20} height={20} viewBox="0 0 24 24">
      <Path fill="#FFFFFF" d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.57.1.78-.25.78-.55v-1.94c-3.2.7-3.87-1.54-3.87-1.54-.52-1.33-1.28-1.68-1.28-1.68-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.02 1.75 2.68 1.24 3.34.95.1-.74.4-1.24.73-1.53-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.62 1.58.23 2.75.11 3.04.73.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.39-5.25 5.67.41.35.78 1.05.78 2.12v3.14c0 .31.21.66.79.55A11.51 11.51 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z" />
    </Svg>""",
    }

    has_oauth = bool(oauth_providers)
    social_buttons_jsx = ""
    if has_oauth:
        btn_items = []
        for o in oauth_providers:
            strat = OAUTH_OPTIONS[o]["clerk_strategy"]
            lbl = OAUTH_OPTIONS[o]["label"]
            svg = icon_svgs[o]
            btn_items.append(
                f"""                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel="Continue with {lbl}"
                  disabled={{isBusy}}
                  onPress={{() => !isBusy && handleSocialAuth('{strat}')}}
                  className="flex-1 flex-row items-center justify-center gap-2 rounded-2xl border border-neutral-200 bg-neutral-100 py-3.5 active:opacity-80 dark:border-neutral-700 dark:bg-charcoal-800"
                >
                  {{loadingStrategy === '{strat}'
                    ? <ActivityIndicator size="small" color="#22D3EE" />
                    : (
                        <>
                          {svg}
                          <Text className="text-sm font-semibold text-neutral-900 dark:text-white">{lbl}</Text>
                        </>
                      )}}
                </Pressable>"""
            )
        social_buttons_jsx = f"""
            <View className="my-5 flex-row items-center gap-3">
              <View className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
              <Text className="text-xs font-medium tracking-widest text-neutral-500 uppercase dark:text-neutral-400">
                Or continue with
              </Text>
              <View className="h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
            </View>

            <View className="flex-row flex-wrap gap-3">
{chr(10).join(btn_items)}
            </View>"""

    svg_import = "import Svg, { Path } from 'react-native-svg';\n" if has_oauth else ""
    social_import = "import useSocialAuth from '@/lib/auth/use-social-auth';\n" if has_oauth else ""
    social_hook = "  const { handleSocialAuth, loadingStrategy } = useSocialAuth();\n" if has_oauth else "  const loadingStrategy = null;\n"

    if provider == "clerk":
        submit_imports = "import { useSignIn, useSignUp } from '@clerk/clerk-expo';\n"
        submit_hooks = """  const { signIn, setActive: setSignInActive, isLoaded: signInLoaded } = useSignIn();
  const { signUp, setActive: setSignUpActive, isLoaded: signUpLoaded } = useSignUp();"""
        submit_body = """      if (mode === 'signIn') {
        if (!signInLoaded) {
          return;
        }
        const res = await signIn.create({ identifier: email.trim(), password });
        if (res.status === 'complete' && res.createdSessionId) {
          await setSignInActive({ session: res.createdSessionId });
          router.replace('/');
        }
        else {
          setError('Sign-in incomplete. Please check your verification step.');
        }
      }
      else {
        if (!signUpLoaded) {
          return;
        }
        const res = await signUp.create({ emailAddress: email.trim(), password });
        if (res.status === 'complete' && res.createdSessionId) {
          await setSignUpActive({ session: res.createdSessionId });
          router.replace('/');
        }
        else {
          setError('Account created — verify your email to finish signing in.');
        }
      }"""
    else:
        submit_imports = "import { authProvider } from '@/lib/auth/provider';\nimport { useAuthStore } from './use-auth-store';\n"
        submit_hooks = "  const storeSignIn = useAuthStore.use.signIn();"
        submit_body = """      if (mode === 'signIn') {
        const session = await authProvider.signIn({ email: email.trim(), password });
        storeSignIn({ access: session.accessToken, refresh: session.refreshToken ?? '' });
        router.replace('/');
      }
      else {
        const session = await authProvider.signUp({ email: email.trim(), password });
        if (session) {
          storeSignIn({ access: session.accessToken, refresh: session.refreshToken ?? '' });
          router.replace('/');
        }
        else {
          setMode('signIn');
          setError('Account created! Please sign in with your credentials.');
        }
      }"""

    return f"""import {{ useRouter }} from 'expo-router';
import * as React from 'react';
import {{
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  TextInput,
}} from 'react-native';
{svg_import}import {{ FocusAwareStatusBar, SafeAreaView, Text, View }} from '@/components/ui';
{social_import}{submit_imports}
type AuthMode = 'signIn' | 'signUp';

export function LoginScreen() {{
  const router = useRouter();
  const [mode, setMode] = React.useState<AuthMode>('signIn');
  const [email, setEmail] = React.useState('');
  const [password, setPassword] = React.useState('');
  const [confirmPassword, setConfirmPassword] = React.useState('');
  const [error, setError] = React.useState<string | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

{social_hook}{submit_hooks}

  const isBusy = submitting || loadingStrategy !== null;

  async function handleSubmit() {{
    setError(null);
    if (!email.trim() || !password) {{
      setError('Please enter your email and password.');
      return;
    }}
    if (mode === 'signUp' && password !== confirmPassword) {{
      setError('Passwords do not match.');
      return;
    }}
    setSubmitting(true);
    try {{
{submit_body}
    }}
    catch (err) {{
      const message = err instanceof Error ? err.message : 'Authentication failed. Please try again.';
      setError(message);
    }}
    finally {{
      setSubmitting(false);
    }}
  }}

  return (
    <>
      <FocusAwareStatusBar />
      <SafeAreaView className="flex-1 bg-white dark:bg-charcoal-950">
        <KeyboardAvoidingView
          className="flex-1"
          behavior={{Platform.OS === 'ios' ? 'padding' : undefined}}
        >
          <ScrollView
            contentContainerClassName="flex-grow justify-center px-6 py-10"
            keyboardShouldPersistTaps="handled"
          >
            <View className="mb-8 items-center">
              <Text className="text-3xl font-extrabold tracking-tight text-neutral-900 dark:text-white">
                {{mode === 'signIn' ? 'Welcome back' : 'Create account'}}
              </Text>
              <Text className="mt-2 text-center text-sm text-neutral-500 dark:text-neutral-400">
                {{mode === 'signIn'
                  ? 'Sign in to continue to your account'
                  : 'Sign up with your email to get started'}}
              </Text>
            </View>

            <View className="mb-6 flex-row rounded-2xl bg-neutral-100 p-1 dark:bg-charcoal-900">
              {{(['signIn', 'signUp'] as const).map(tab => (
                <Pressable
                  key={{tab}}
                  onPress={{() => {{
                    setMode(tab);
                    setError(null);
                  }}}}
                  className={{`flex-1 rounded-xl py-2.5 ${{
                    mode === tab ? 'bg-white dark:bg-charcoal-700' : ''
                  }}`}}
                >
                  <Text
                    className={{`text-center text-sm font-semibold ${{
                      mode === tab
                        ? 'text-neutral-900 dark:text-white'
                        : 'text-neutral-500 dark:text-neutral-400'
                    }}`}}
                  >
                    {{tab === 'signIn' ? 'Sign In' : 'Sign Up'}}
                  </Text>
                </Pressable>
              ))}}
            </View>

            <View className="gap-4">
              <View>
                <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                  Email
                </Text>
                <TextInput
                  value={{email}}
                  onChangeText={{setEmail}}
                  placeholder="you@example.com"
                  placeholderTextColor="#9CA3AF"
                  keyboardType="email-address"
                  autoCapitalize="none"
                  autoComplete="email"
                  className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                />
              </View>

              <View>
                <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                  Password
                </Text>
                <TextInput
                  value={{password}}
                  onChangeText={{setPassword}}
                  placeholder="••••••••"
                  placeholderTextColor="#9CA3AF"
                  secureTextEntry
                  autoCapitalize="none"
                  className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                />
              </View>

              {{mode === 'signUp' && (
                <View>
                  <Text className="mb-1.5 text-xs font-medium text-neutral-600 dark:text-neutral-300">
                    Confirm Password
                  </Text>
                  <TextInput
                    value={{confirmPassword}}
                    onChangeText={{setConfirmPassword}}
                    placeholder="••••••••"
                    placeholderTextColor="#9CA3AF"
                    secureTextEntry
                    autoCapitalize="none"
                    className="rounded-xl border border-neutral-200 bg-neutral-50 px-4 py-3 text-base text-neutral-900 dark:border-neutral-700 dark:bg-charcoal-900 dark:text-white"
                  />
                </View>
              )}}

              {{error && (
                <Text className="text-center text-sm text-red-500">
                  {{error}}
                </Text>
              )}}

              <Pressable
                accessibilityRole="button"
                disabled={{isBusy}}
                onPress={{handleSubmit}}
                className="mt-2 items-center justify-center rounded-2xl bg-cyan-500 py-3.5 active:opacity-85"
              >
                {{submitting
                  ? <ActivityIndicator size="small" color="#FFFFFF" />
                  : (
                      <Text className="text-base font-bold text-white">
                        {{mode === 'signIn' ? 'Sign In' : 'Create Account'}}
                      </Text>
                    )}}
              </Pressable>
            </View>{social_buttons_jsx}
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </>
  );
}}

export default LoginScreen;
"""


def _sync_root_layout_auth(provider: str, dry_run: bool) -> bool:
    rl_path = ROOT / "src" / "app" / "_layout.tsx"
    if not rl_path.exists():
        return False

    def _transform(src: str) -> str:
        if provider == "clerk":
            imp = "import { ClerkProvider } from '@clerk/clerk-expo';\nimport { CLERK_PUBLISHABLE_KEY, clerkTokenCache } from '@/lib/auth/provider';"
            hyd = "// Clerk manages session hydration automatically via <ClerkProvider>."
            open_tag = "<ClerkProvider publishableKey={CLERK_PUBLISHABLE_KEY} tokenCache={clerkTokenCache}>"
            close_tag = "</ClerkProvider>"
        else:
            imp = "import { hydrateAuth } from '@/features/auth/use-auth-store';"
            hyd = "hydrateAuth();"
            open_tag = ""
            close_tag = ""

        out = re.sub(
            r"// BEGIN rn-template:auth-import.*?// END rn-template:auth-import",
            f"// BEGIN rn-template:auth-import\n{imp}\n// END rn-template:auth-import",
            src,
            flags=re.S,
        )
        out = re.sub(
            r"// BEGIN rn-template:auth-hydrate.*?// END rn-template:auth-hydrate",
            f"// BEGIN rn-template:auth-hydrate\n{hyd}\n// END rn-template:auth-hydrate",
            out,
            flags=re.S,
        )
        out = re.sub(
            r"\{\/\* BEGIN rn-template:auth-provider-open \*\/\}.*?\{\/\* END rn-template:auth-provider-open \*\/\}",
            "{/* BEGIN rn-template:auth-provider-open */}"
            + (f"\n          {open_tag}\n          " if open_tag else "\n          ")
            + "{/* END rn-template:auth-provider-open */}",
            out,
            flags=re.S,
        )
        out = re.sub(
            r"\{\/\* BEGIN rn-template:auth-provider-close \*\/\}.*?\{\/\* END rn-template:auth-provider-close \*\/\}",
            "{/* BEGIN rn-template:auth-provider-close */}"
            + (f"\n          {close_tag}\n          " if close_tag else "\n          ")
            + "{/* END rn-template:auth-provider-close */}",
            out,
            flags=re.S,
        )
        return out

    return update_file(rl_path, _transform, dry_run)


def _sync_tab_layout_auth(provider: str, dry_run: bool) -> bool:
    tl_path = ROOT / "src" / "app" / "(app)" / "_layout.tsx"
    if not tl_path.exists():
        return False

    def _transform(src: str) -> str:
        if provider == "clerk":
            imp = "import { useAuth } from '@clerk/clerk-expo';"
            guard = """  const { isLoaded, isSignedIn } = useAuth();

  if (!isLoaded) {
    return null;
  }
  if (isFirstTime) {
    return <Redirect href="/onboarding" />;
  }
  if (!isSignedIn) {
    return <Redirect href="/login" />;
  }"""
        else:
            imp = "import { useAuthStore as useAuth } from '@/features/auth/use-auth-store';"
            guard = """  const status = useAuth.use.status();

  if (isFirstTime) {
    return <Redirect href="/onboarding" />;
  }
  if (status === 'signOut') {
    return <Redirect href="/login" />;
  }"""

        out = re.sub(
            r"// BEGIN rn-template:tab-auth-import.*?// END rn-template:tab-auth-import",
            f"// BEGIN rn-template:tab-auth-import\n{imp}\n// END rn-template:tab-auth-import",
            src,
            flags=re.S,
        )
        out = re.sub(
            r"  // BEGIN rn-template:tab-auth-guard.*?  // END rn-template:tab-auth-guard",
            f"  // BEGIN rn-template:tab-auth-guard\n{guard}\n  // END rn-template:tab-auth-guard",
            out,
            flags=re.S,
        )
        return out

    return update_file(tl_path, _transform, dry_run)


def detect_current_auth_provider() -> str:
    state = load_state()
    if state and state.get("auth_provider") in AUTH_PROVIDERS:
        return str(state["auth_provider"])
    provider_file = ROOT / "src" / "lib" / "auth" / "provider.ts"
    if provider_file.exists():
        content = provider_file.read_text(encoding="utf-8")
        for key in ("supabase", "firebase", "clerk", "custom"):
            if f"provider: '{key}'" in content:
                return key
    return "custom"


def _upsert_env_vars(env_path: Path, vars_to_add: dict[str, str], comment: str, dry_run: bool) -> bool:
    existing = env_path.read_text(encoding="utf-8") if env_path.exists() else ""
    existing_keys = set(re.findall(r"^([A-Z0-9_]+)=", existing, flags=re.M))
    missing = {k: v for k, v in vars_to_add.items() if k not in existing_keys}
    if not missing:
        return False
    block = f"\n# {comment}\n" + "\n".join(f"{k}={v}" for k, v in missing.items()) + "\n"
    if not dry_run:
        env_path.write_text(existing.rstrip() + "\n" + block, encoding="utf-8")
    return True


def apply_auth_provider(
    provider: str,
    dry_run: bool,
    oauth_providers: Optional[list[str]] = None,
) -> list[str]:
    """Write auth provider boilerplate, useSocialAuth hook, unified LoginScreen, layouts, and .env."""
    if provider not in AUTH_PROVIDERS:
        return []
    if oauth_providers is None:
        state = load_state() or {}
        saved = state.get("oauth_providers")
        oauth_providers = [o for o in saved if o in OAUTH_OPTIONS] if isinstance(saved, list) else ["google", "microsoft"]

    info = AUTH_PROVIDERS[provider]
    changed: list[str] = []
    provider_file = ROOT / "src" / "lib" / "auth" / "provider.ts"
    if not dry_run:
        provider_file.parent.mkdir(parents=True, exist_ok=True)
    current = provider_file.read_text(encoding="utf-8") if provider_file.exists() else ""
    template = str(info["template"])
    if current != template:
        if not dry_run:
            provider_file.write_text(template, encoding="utf-8")
        changed.append(f"src/lib/auth/provider.ts ({info['label']})")

    social_file = ROOT / "src" / "lib" / "auth" / "use-social-auth.ts"
    social_code = render_use_social_auth(provider, oauth_providers)
    if (social_file.read_text(encoding="utf-8") if social_file.exists() else "") != social_code:
        if not dry_run:
            social_file.parent.mkdir(parents=True, exist_ok=True)
            social_file.write_text(social_code, encoding="utf-8")
        oauth_desc = ", ".join(oauth_providers) if oauth_providers else "none"
        changed.append(f"src/lib/auth/use-social-auth.ts ({provider}; oauth: {oauth_desc})")

    login_file = ROOT / "src" / "features" / "auth" / "login-screen.tsx"
    login_code = render_login_screen(provider, oauth_providers)
    if (login_file.read_text(encoding="utf-8") if login_file.exists() else "") != login_code:
        if not dry_run:
            login_file.parent.mkdir(parents=True, exist_ok=True)
            login_file.write_text(login_code, encoding="utf-8")
        changed.append(f"src/features/auth/login-screen.tsx (unified Sign In / Sign Up)")

    if _sync_root_layout_auth(provider, dry_run):
        changed.append(f"src/app/_layout.tsx (synced auth wrapper for {provider})")
    if _sync_tab_layout_auth(provider, dry_run):
        changed.append(f"src/app/(app)/_layout.tsx (synced auth guard for {provider})")

    env_vars = info["env"]
    assert isinstance(env_vars, dict)
    if _upsert_env_vars(ROOT / ".env", env_vars, f"Auth provider: {provider}", dry_run):
        changed.append(f".env (added {provider} EXPO_PUBLIC_* placeholders)")
    return changed


def sync_auth_dependencies(
    provider: str,
    pm: str,
    dry_run: bool,
    install_sdk: bool = True,
    remove_inactive: bool = False,
) -> dict[str, object]:
    """Install/remove auth provider SDKs with the picked package manager."""
    resolved_pm = pm if pm in PM_CONFIG else detect_current_pm()
    if resolved_pm not in PM_CONFIG:
        resolved_pm = "pnpm"
    pm_info = PM_CONFIG[resolved_pm]
    add_pkgs = list(AUTH_PROVIDERS[provider]["packages"]) if install_sdk else []
    all_auth_pkgs = [
        pkg for pid, pdata in AUTH_PROVIDERS.items() if pid != provider for pkg in pdata["packages"]
    ]
    rem_pkgs = _installed_in_project(all_auth_pkgs) if remove_inactive else []
    rem_cmd = [*pm_info["remove_cmd"].split(), *rem_pkgs] if rem_pkgs else []
    add_cmd = [*pm_info["add_cmd"].split(), *add_pkgs] if add_pkgs else []
    rem_str = " ".join(rem_cmd)
    add_str = " ".join(add_cmd)
    combined = " && ".join(s for s in (rem_str, add_str) if s) or "(no SDK changes needed)"

    if dry_run or (not rem_cmd and not add_cmd):
        return {
            "step": "auth_sync",
            "command": combined,
            "remove_command": rem_str,
            "add_command": add_str,
            "ok": True,
            "dry_run": dry_run,
        }

    warnings: list[str] = []
    if rem_cmd:
        rem_res = run_step(rem_cmd, "auth_remove")
        if not rem_res["ok"]:
            if rem_res.get("returncode") == 127:
                rem_res["command"] = combined
                return rem_res
            warnings.append(f"`{rem_str}` exited with {rem_res.get('returncode')}")
    add_res: dict[str, object] = {"ok": True, "returncode": 0, "stderr_tail": ""}
    if add_cmd:
        add_res = run_step(add_cmd, "auth_add")
    res: dict[str, object] = {
        "step": "auth_sync",
        "command": combined,
        "remove_command": rem_str,
        "add_command": add_str,
        "ok": bool(add_res["ok"]),
        "returncode": add_res.get("returncode", 0),
        "stderr_tail": add_res.get("stderr_tail", ""),
    }
    if warnings:
        res["warning"] = " | ".join(warnings)
    return res


def run_reset_project(dry_run: bool, yes: bool = True) -> dict[str, object]:
    """Run scripts/reset-project.js to minimize the app to 2 tabs (Home + Settings)."""
    script = ROOT / "scripts" / "reset-project.js"
    if not script.exists():
        return {"step": "reset_project", "command": "node scripts/reset-project.js", "ok": False, "returncode": 1, "stderr_tail": "scripts/reset-project.js not found"}
    cmd = ["node", str(script.relative_to(ROOT))]
    if dry_run:
        cmd.append("--dry-run")
    elif yes:
        cmd.append("--yes")
    return run_step(cmd, "reset_project")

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
    parser.add_argument("--ndk-version", help="Android NDK version (e.g. 27.1.12297006) or 'auto' to use latest valid installed NDK")
    parser.add_argument("--reanimated-cxx-dir", help="Short CMake .cxx staging dir for react-native-reanimated (fixes Windows 260-char MAX_PATH failure, e.g. D:/cxx/rnr)")
    parser.add_argument("--full", action="store_true", help="Force full first-time wizard even if already initialized")
    parser.add_argument("--status", action="store_true", help="Inspect current configuration and state without modifying files")
    parser.add_argument("--schema", action="store_true", help="Print JSON schema for --config files and exit")
    parser.add_argument("--config", help="Path to a JSON config file to apply non-interactively")
    parser.add_argument("--preset", choices=["minimal", "standard", "full"], help="Orchestrator preset (full enables --install and --verify)")
    parser.add_argument("--install", action="store_true", help="Run package manager install after applying changes")
    parser.add_argument("--verify", action="store_true", help="Run type-check, lint, lint:translations, and test after applying changes")
    parser.add_argument("--oauth", type=str, help="Comma-separated OAuth providers for useSocialAuth (google,microsoft,apple,github or none)")
    parser.add_argument("--auth", choices=["custom", "supabase", "firebase", "clerk"], help="Configure auth provider boilerplate (custom, supabase, firebase, clerk)")
    parser.add_argument("--reset-project", action="store_true", help="Minimize app to 2 tabs (blank Home + Settings) with backup")
    parser.add_argument("--ai-docs", choices=["keep", "init", "bootstrap", "reset"], help="Manage two-tier .ai/ docs (bootstrap drafts unset human docs & updates live agent docs)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output for agents and CI")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files")
    parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt")
    return parser.parse_args()



STATE_FILE = ROOT / ".rn-template.json"


def load_state() -> Optional[dict[str, object]]:
    if not STATE_FILE.exists():
        return None
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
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
    STATE_FILE.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def detect_current_pm() -> str:
    pkg_json = ROOT / "package.json"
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


def detect_current_mode() -> str:
    state = load_state()
    if state and state.get("mode") in ("dev-build", "expo-go"):
        return str(state["mode"])
    pkg_json = ROOT / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            deps = data.get("dependencies", {})
            if isinstance(deps, dict) and "react-native-mmkv" in deps:
                return "dev-build"
            return "expo-go"
        except json.JSONDecodeError:
            pass
    return "dev-build"




def find_android_sdk() -> Optional[Path]:
    candidates: list[Path] = []
    for env_key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(Path(val))
    home = Path.home()
    candidates.extend([
        home / "AppData" / "Local" / "Android" / "Sdk",
        home / "Library" / "Android" / "sdk",
        home / "Android" / "Sdk",
    ])
    for c in candidates:
        if c.exists():
            return c
    return None


def _ndk_sort_key(ver: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", ver)]
    return tuple(nums) if nums else (0,)


def detect_installed_ndks() -> dict[str, object]:
    sdk = find_android_sdk()
    valid: list[str] = []
    broken: list[str] = []
    if sdk and (sdk / "ndk").is_dir():
        for entry in (sdk / "ndk").iterdir():
            if not entry.is_dir():
                continue
            if (entry / "source.properties").is_file():
                valid.append(entry.name)
            else:
                broken.append(entry.name)
    valid.sort(key=_ndk_sort_key, reverse=True)
    broken.sort(key=_ndk_sort_key, reverse=True)
    return {
        "sdk_path": str(sdk) if sdk else None,
        "installed_valid": valid,
        "installed_broken": broken,
    }




def detect_installed_cmakes() -> dict[str, object]:
    sdk = find_android_sdk()
    valid: list[str] = []
    if sdk and (sdk / "cmake").is_dir():
        for entry in (sdk / "cmake").iterdir():
            if not entry.is_dir():
                continue
            has_ninja = (entry / "bin" / "ninja.exe").is_file() or (entry / "bin" / "ninja").is_file()
            if has_ninja:
                valid.append(entry.name)
    valid.sort(key=_ndk_sort_key, reverse=True)
    return {
        "sdk_path": str(sdk) if sdk else None,
        "installed_valid": valid,
        "latest": valid[0] if valid else None,
    }


def detect_current_ndk_setting() -> str:
    state = load_state()
    if state and state.get("ndk_version"):
        return str(state["ndk_version"])
    gp = ROOT / "android" / "gradle.properties"
    if gp.exists():
        m = re.search(r"^android\.ndkVersion\s*=\s*(.+)$", gp.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return m.group(1).strip()
    return "auto"


def _default_cxx_dir() -> str:
    drive = ROOT.drive.rstrip(":\\/") if ROOT.drive else ""
    if drive:
        return f"{drive}:/cxx/rnr"
    return "D:/cxx/rnr" if os.name == "nt" else "/tmp/cxx/rnr"


def _patch_reanimated_cxx_dir(path: Path, staging_dir: str, dry_run: bool, cmake_version: Optional[str] = None) -> bool:
    raw = path.read_text(encoding="utf-8")
    norm_dir = staging_dir.replace("\\", "/").strip()
    cmake_ver_line = f'    proj.android.externalNativeBuild.cmake.version = "{cmake_version}"\n' if cmake_version else ""
    block = (
        "// BEGIN rn-template Reanimated CXX fix\n"
        "subprojects { proj ->\n"
        '  proj.plugins.withId("com.android.library") {\n'
        f"{cmake_ver_line}"
        '    if (proj.name == "react-native-reanimated") {\n'
        f'      proj.android.externalNativeBuild.cmake.buildStagingDirectory = file("{norm_dir}")\n'
        "    }\n"
        "  }\n"
        "}\n"
        "// END rn-template Reanimated CXX fix"
    )
    marker_re = r"// BEGIN rn-template Reanimated CXX fix.*?// END rn-template Reanimated CXX fix"
    if re.search(marker_re, raw, re.DOTALL):
        new_raw = re.sub(marker_re, block, raw, flags=re.DOTALL)
    else:
        new_raw = raw.rstrip() + "\n\n" + block + "\n"
    if new_raw != raw:
        if not dry_run:
            path.write_text(new_raw, encoding="utf-8")
        return True
    return False




def _patch_app_cxx_dir(path: Path, staging_dir: str, dry_run: bool, cmake_version: Optional[str] = None) -> bool:
    raw = path.read_text(encoding="utf-8")
    norm_dir = staging_dir.replace("\\", "/").strip() + "_app"
    cmake_ver_line = f'            version "{cmake_version}"\n' if cmake_version else ""
    block = (
        "    // BEGIN rn-template App CXX fix\n"
        "    externalNativeBuild {\n"
        "        cmake {\n"
        f'            buildStagingDirectory file("{norm_dir}")\n'
        f"{cmake_ver_line}"
        "        }\n"
        "    }\n"
        "    defaultConfig {\n"
        "        externalNativeBuild {\n"
        "            cmake {\n"
        '                arguments "-DCMAKE_OBJECT_PATH_MAX=200"\n'
        "            }\n"
        "        }\n"
        "    }\n"
        "    // END rn-template App CXX fix"
    )
    marker_re = r"[ \t]*// BEGIN rn-template App CXX fix.*?// END rn-template App CXX fix"
    if re.search(marker_re, raw, re.DOTALL):
        new_raw = re.sub(marker_re, block, raw, flags=re.DOTALL)
    else:
        m = re.search(r"^android\s*\{\s*$", raw, re.MULTILINE)
        if m:
            new_raw = raw[:m.end()] + "\n" + block + raw[m.end():]
        else:
            new_raw = raw.rstrip() + "\n\nandroid {\n" + block + "\n}\n"
    if new_raw != raw:
        if not dry_run:
            path.write_text(new_raw, encoding="utf-8")
        return True
    return False


def _patch_root_build_gradle(path: Path, resolved: str, resolved_path: Optional[str], dry_run: bool) -> bool:
    raw = path.read_text(encoding="utf-8")
    new_raw = raw

    ndk_path_line = f'      ndkPath = "{resolved_path}"\n' if resolved_path else ""
    block = (
        "// BEGIN rn-template NDK override\n"
        "allprojects {\n"
        "  ext {\n"
        f'    ndkVersion = "{resolved}"\n'
        "  }\n"
        "}\n\n"
        "subprojects {\n"
        '  plugins.withId("com.android.library") {\n'
        "    android {\n"
        f'      ndkVersion = "{resolved}"\n'
        f"{ndk_path_line}"
        "    }\n"
        "  }\n"
        '  plugins.withId("com.android.application") {\n'
        "    android {\n"
        f'      ndkVersion = "{resolved}"\n'
        f"{ndk_path_line}"
        "    }\n"
        "  }\n"
        "}\n"
        "// END rn-template NDK override"
    )

    marker_re = r"// BEGIN rn-template NDK override.*?// END rn-template NDK override"
    if re.search(marker_re, new_raw, re.DOTALL):
        new_raw = re.sub(marker_re, block, new_raw, flags=re.DOTALL)
    else:
        # Also update any existing ndkVersion literals
        new_raw = re.sub(
            r'(ndkVersion\s*=\s*findProperty\([^)]+\)\s*\?:\s*")[^"]+(")',
            rf"\g<1>{resolved}\g<2>",
            new_raw,
        )
        new_raw = re.sub(
            r'(ndkVersion\s+")[0-9.]+(")',
            rf"\g<1>{resolved}\g<2>",
            new_raw,
        )
        # Insert BEFORE apply plugin lines so allprojects.ext runs before plugins evaluate
        m = re.search(r'^apply\s+plugin:', new_raw, re.MULTILINE)
        if m:
            new_raw = new_raw[:m.start()] + block + "\n\n" + new_raw[m.start():]
        else:
            new_raw = new_raw.rstrip() + "\n\n" + block + "\n"

    if new_raw != raw:
        if not dry_run:
            path.write_text(new_raw, encoding="utf-8")
        return True
    return False


def _patch_app_build_gradle(path: Path, resolved: str, resolved_path: Optional[str], dry_run: bool) -> bool:
    raw = path.read_text(encoding="utf-8")
    new_raw = raw

    # Update or remove existing ndkVersion / ndkPath inside android { ... }
    if re.search(r'^\s*ndkVersion\s+.*$', new_raw, re.MULTILINE):
        new_raw = re.sub(
            r'^(\s*)ndkVersion\s+.*$',
            rf'\g<1>ndkVersion "{resolved}"',
            new_raw,
            flags=re.MULTILINE,
        )
        inserted_ver = True
    else:
        inserted_ver = False

    if resolved_path:
        if re.search(r'^\s*ndkPath\s+.*$', new_raw, re.MULTILINE):
            new_raw = re.sub(
                r'^(\s*)ndkPath\s+.*$',
                rf'\g<1>ndkPath "{resolved_path}"',
                new_raw,
                flags=re.MULTILINE,
            )
            inserted_path = True
        else:
            inserted_path = False
    else:
        inserted_path = True

    lines_to_insert: list[str] = []
    if not inserted_ver:
        lines_to_insert.append(f'    ndkVersion "{resolved}"')
    if not inserted_path and resolved_path:
        lines_to_insert.append(f'    ndkPath "{resolved_path}"')

    if lines_to_insert:
        m = re.search(r'^android\s*\{\s*$', new_raw, re.MULTILINE)
        if m:
            insert_block = "\n" + "\n".join(lines_to_insert)
            new_raw = new_raw[:m.end()] + insert_block + new_raw[m.end():]
        else:
            block = "\nandroid {\n" + "\n".join(lines_to_insert) + "\n}\n"
            new_raw = new_raw.rstrip() + "\n" + block

    if new_raw != raw:
        if not dry_run:
            path.write_text(new_raw, encoding="utf-8")
        return True
    return False


def apply_ndk_version(ndk_version: str, dry_run: bool, run_prebuild: bool = False, pm: str = "pnpm", reanimated_cxx_dir: str = "") -> list[str]:
    changed: list[str] = []
    target = ndk_version.strip() or "auto"
    info = detect_installed_ndks()
    valid = info["installed_valid"]
    assert isinstance(valid, list)
    sdk_path = info["sdk_path"]

    if target == "auto":
        if not valid:
            return changed
        resolved = valid[0]
    else:
        resolved = target

    resolved_path: Optional[str] = None
    if sdk_path:
        candidate = Path(str(sdk_path)) / "ndk" / resolved
        resolved_path = candidate.as_posix()

    if run_prebuild and not (ROOT / "android").exists() and not dry_run:
        run_prefix = PM_CONFIG.get(pm, PM_CONFIG["pnpm"])["run_prefix"].strip().split()
        subprocess.run([*run_prefix, "prebuild:development"], cwd=ROOT, check=False)
        changed.append("ran prebuild:development to generate android/")

    gradle_props = ROOT / "android" / "gradle.properties"
    if gradle_props.exists():
        raw = gradle_props.read_text(encoding="utf-8")
        line = f"android.ndkVersion={resolved}"
        if re.search(r"^android\.ndkVersion\s*=.*$", raw, re.MULTILINE):
            new_raw = re.sub(r"^android\.ndkVersion\s*=.*$", line, raw, flags=re.MULTILINE)
        else:
            new_raw = raw.rstrip() + f"\n{line}\n"
        if new_raw != raw:
            if not dry_run:
                gradle_props.write_text(new_raw, encoding="utf-8")
            changed.append(f"android/gradle.properties (android.ndkVersion={resolved})")

    for app_gradle in (ROOT / "android" / "app" / "build.gradle", ROOT / "android" / "app" / "src" / "build.gradle"):
        if app_gradle.exists():
            if _patch_app_build_gradle(app_gradle, resolved, resolved_path, dry_run):
                rel = app_gradle.relative_to(ROOT).as_posix()
                suffix = f'ndkVersion="{resolved}", ndkPath="{resolved_path}"' if resolved_path else f'ndkVersion="{resolved}"'
                changed.append(f"{rel} ({suffix})")

    build_gradle = ROOT / "android" / "build.gradle"
    if build_gradle.exists():
        if _patch_root_build_gradle(build_gradle, resolved, resolved_path, dry_run):
            changed.append(f"android/build.gradle (allprojects/subprojects NDK override={resolved})")

    if reanimated_cxx_dir.strip():
        cmake_info = detect_installed_cmakes()
        latest_cmake = cmake_info["latest"] if isinstance(cmake_info["latest"], str) else None
        if build_gradle.exists() and _patch_reanimated_cxx_dir(build_gradle, reanimated_cxx_dir, dry_run, cmake_version=latest_cmake):
            label = f"Reanimated CXX stagingDir={reanimated_cxx_dir}" + (f", cmake={latest_cmake}" if latest_cmake else "")
            changed.append(f"android/build.gradle ({label})")
        app_gradle = ROOT / "android" / "app" / "build.gradle"
        if app_gradle.exists() and _patch_app_cxx_dir(app_gradle, reanimated_cxx_dir, dry_run, cmake_version=latest_cmake):
            label = f"App CXX stagingDir={reanimated_cxx_dir}_app" + (f", cmake={latest_cmake}" if latest_cmake else "")
            changed.append(f"android/app/build.gradle ({label})")

    return changed


def run_category_menu(args: argparse.Namespace) -> None:
    """Interactive categorized menu shown on subsequent launches after first-time setup."""
    while True:
        current = detect_current_values()
        current_pm = detect_current_pm()
        current_mode = detect_current_mode()

        print()
        print(bold(cyan("╔══════════════════════════════════════════════════════╗")))
        print(bold(cyan("║         rn-template Configuration Menu               ║")))
        print(bold(cyan("╚══════════════════════════════════════════════════════╝")))
        print(dim(f"Project already initialized ({STATE_FILE.name} found). Pick a category:\n"))

        id_info = f"({current['name']}, {current['slug']}, v{current['version']}, {current['scheme']}://)"
        pkg_info = f"({current['package']} / {current['bundle_id']})"
        eas_info = f"(owner: {current['owner'] or 'none'}, project: {current['eas_project_id'] or 'unset'})"
        env_info = f"(API: {current['api_url']}, bg: {current['bg_color']})"
        print(f"  {cyan('1')} {bold('App Identity')}        {dim(id_info)}")
        print(f"  {cyan('2')} {bold('Store & Bundle IDs')}  {dim(pkg_info)}")
        print(f"  {cyan('3')} {bold('Expo / EAS Config')}   {dim(eas_info)}")
        print(f"  {cyan('4')} {bold('Env & Branding')}      {dim(env_info)}")
        print(f"  {cyan('5')} {bold('Package Manager')}     {dim(f'(current: {current_pm})')}")
        mode_label = "dev-build (MMKV)" if current_mode == "dev-build" else "expo-go (AsyncStorage)"
        ai_st = get_ai_docs_status()
        ai_info = f"(rules: {ai_st['human_rules_status']}, goals: {ai_st['human_goals_status']})"
        ndk_setting = detect_current_ndk_setting()
        ndk_info = detect_installed_ndks()
        valid_ndks = ndk_info["installed_valid"]
        assert isinstance(valid_ndks, list)
        ndk_summary = f"(setting: {ndk_setting}, valid: {', '.join(valid_ndks) if valid_ndks else 'none'})"
        print(f"  {cyan('6')} {bold('Runtime Mode')}        {dim(f'(current: {mode_label})')}")
        print(f"  {cyan('7')} {bold('Android NDK')}         {dim(ndk_summary)}")
        print(f"  {cyan('8')} {bold('Template Cleanup')}    {dim('(reset .git, remove cli/docs, swap README)')}")
        print(f"  {cyan('9')} {bold('AI Agent Docs')}       {dim(ai_info)}")
        print(f"  {cyan('10')} {bold('Auth Provider')}      {dim(f'(current: {detect_current_auth_provider()})')}")
        print(f"  {cyan('11')} {bold('Run Full Wizard')}    {dim('(show all options in sequence)')}")
        print(f"  {cyan('0')} {bold('Exit')}")
        print()

        choice = prompt("Select a category (0-10)", "0")
        if choice == "0":
            print(dim("Goodbye!"))
            return
        if choice == "11":
            run_full_wizard(args)
            return

        cfg: dict[str, object] = {
            **current,
            "mode": current_mode,
            "pm": current_pm,
            "ndk_version": ndk_setting,
            "delete_other_pm": False,
            "reset_git": False,
            "remove_cli_docs": False,
            "replace_readme": False,
        }

        if choice == "1":
            print(f"\n{bold('App Identity')}")
            name = prompt("App display name", current["name"])
            slug = prompt("Expo slug / package.json name", slugify(name), validate_slug)
            scheme = prompt("Deep-link URL scheme", schemify(name), validate_scheme)
            version = prompt("App version", current["version"], validate_semver)
            cfg.update({"name": name, "slug": slug, "scheme": scheme, "version": version})
        elif choice == "2":
            print(f"\n{bold('Store & Bundle IDs')}")
            package = prompt("Android package name", current["package"], validate_package_id)
            bundle_id = prompt("iOS bundle identifier", package, validate_package_id)
            cfg.update({"package": package, "bundle_id": bundle_id})
        elif choice == "3":
            print(f"\n{bold('Expo / EAS Config')}")
            owner = prompt("Expo account owner (username or org)", current["owner"], allow_empty=True)
            eas_project_id = prompt(
                "EAS Project ID (leave blank to run `eas init` later)",
                current["eas_project_id"],
                validate_uuid_or_empty,
                allow_empty=True,
            )
            cfg.update({"owner": owner, "eas_project_id": eas_project_id})
        elif choice == "4":
            print(f"\n{bold('Environment & Branding')}")
            api_url = prompt("API base URL (.env EXPO_PUBLIC_API_URL)", current["api_url"], validate_url_or_empty, allow_empty=True)
            repo_url = prompt("GitHub repository URL (optional)", current["repo_url"], validate_url_or_empty, allow_empty=True)
            bg_color = prompt("Splash & adaptive icon background color", current["bg_color"], validate_hex_color)
            cfg.update({"api_url": api_url, "repo_url": repo_url, "bg_color": bg_color})
        elif choice == "5":
            print(f"\n{bold('Package Manager')}")
            pm_map = {"1": "pnpm", "2": "npm", "3": "yarn", "4": "bun"}
            default_idx = {"pnpm": "1", "npm": "2", "yarn": "3", "bun": "4"}.get(current_pm, "1")
            print(f"  {cyan('1')} pnpm  {cyan('2')} npm  {cyan('3')} yarn  {cyan('4')} bun")
            pm_pick = prompt("Choose package manager (1-4)", default_idx)
            pm = pm_map.get(pm_pick.strip(), current_pm)
            delete_others = prompt_bool(f"Delete config/lock files for package managers other than {pm}?", False)
            cfg.update({"pm": pm, "delete_other_pm": delete_others})
        elif choice == "6":
            print(f"\n{bold('Runtime Mode (Expo Go vs Native Build)')}")
            default_mode_idx = "2" if current_mode == "expo-go" else "1"
            print(f"  {cyan('1')} Development / Native Build {dim('(react-native-mmkv + Nitro — fastest, full native)')}")
            print(f"  {cyan('2')} Expo Go                    {dim('(AsyncStorage adapter — instant preview, no rebuild)')}")
            mode_pick = prompt("Choose runtime mode (1 or 2)", default_mode_idx)
            chosen_mode = "expo-go" if mode_pick.strip() == "2" else "dev-build"
            cfg["mode"] = chosen_mode
            _, other_candidates = _mode_package_specs(chosen_mode)
            other_installed = _installed_in_project(other_candidates)
            if other_installed:
                other_list = ", ".join(other_installed)
                cfg["remove_inactive_mode_pkgs"] = prompt_bool(
                    f"Remove inactive package(s) ({other_list})? (No keeps them installed)",
                    True,
                )
            else:
                cfg["remove_inactive_mode_pkgs"] = True
        elif choice == "7":
            print(f"\n{bold('Android NDK Configuration')}")
            broken_ndks = ndk_info["installed_broken"]
            assert isinstance(broken_ndks, list)
            print(f"  SDK path:    {ndk_info['sdk_path'] or '(not detected)'}")
            print(f"  Valid NDKs:  {', '.join(valid_ndks) if valid_ndks else '(none with source.properties)'}")
            if broken_ndks:
                print(yellow(f"  Broken NDKs (missing source.properties): {', '.join(broken_ndks)}"))
            default_pick = valid_ndks[0] if (ndk_setting == "auto" and valid_ndks) else ndk_setting
            entered = prompt("NDK version or 'auto' (uses latest valid installed)", default_pick)
            cfg["ndk_version"] = entered.strip() or "auto"
            if not (ROOT / "android").exists():
                cfg["run_prebuild"] = prompt_bool("android/ folder not found. Run prebuild:development first to inject ndkVersion & ndkPath?", True)
            print()
            print(yellow("  ⚠ Windows MAX_PATH Warning: react-native-reanimated CMake/Ninja builds can fail with"))
            print(yellow("    `ninja: error: mkdir(...): No such file or directory` if your project path exceeds 260 chars."))
            if prompt_bool("Add optional Reanimated short .cxx staging dir fix to android/build.gradle?", os.name == "nt"):
                cfg["reanimated_cxx_dir"] = prompt("Short .cxx staging directory", _default_cxx_dir())
            else:
                cfg["reanimated_cxx_dir"] = ""
                print(yellow("  ! Skipped. If Ninja fails on Windows, re-run Category 7, use `subst Z: <repo>`, or see TROUBLESHOOTING.md."))
        elif choice == "8":
            print(f"\n{bold('Template Cleanup')}")
            cfg["reset_git"] = prompt_bool("Reset .git history and initialize a fresh repo?", False)
            cfg["remove_cli_docs"] = prompt_bool("Remove template cli/ and docs/ directories?", False)
            cfg["replace_readme"] = prompt_bool("Replace README.md with README-project.md?", False)
            cfg["run_reset_project"] = prompt_bool("Minimize app to 2-tab starter (blank Home + Settings)?", False)
        elif choice == "9":
            print(f"\n{bold('AI Agent Docs (.ai/)')}")
            print(f"  {cyan('1')} bootstrap {dim('(update live .ai/agent/ + draft unset .ai/human/ docs)')}")
            print(f"  {cyan('2')} init      {dim('(ensure .ai/ folders exist without overwriting)')}")
            print(f"  {cyan('3')} reset     {dim('(reset .ai/agent/ while protecting .ai/human/)')}")
            print(f"  {cyan('4')} keep      {dim('(do nothing)')}")
            pick = prompt("Choose AI docs action (1-4)", "1")
            cfg["ai_docs"] = {"1": "bootstrap", "2": "init", "3": "reset", "4": "keep"}.get(pick.strip(), "bootstrap")
        elif choice == "10":
            print(f"\n{bold('Auth Provider')}")
            cur_auth = detect_current_auth_provider()
            auth_map = {"1": "custom", "2": "supabase", "3": "firebase", "4": "clerk"}
            def_idx = {"custom": "1", "supabase": "2", "firebase": "3", "clerk": "4"}.get(cur_auth, "1")
            print(f"  {cyan('1')} Custom REST / JWT  {dim('(zero extra deps, uses EXPO_PUBLIC_API_URL)')}")
            print(f"  {cyan('2')} Supabase Auth      {dim('(@supabase/supabase-js + MMKV/AsyncStorage adapter)')}")
            print(f"  {cyan('3')} Firebase Auth      {dim('(firebase modular SDK + EXPO_PUBLIC_FIREBASE_*)')}")
            print(f"  {cyan('4')} Clerk Auth (Expo)  {dim('(@clerk/clerk-expo + tokenCache helper)')}")
            auth_pick = prompt("Choose auth provider (1-4)", def_idx)
            chosen_auth = auth_map.get(auth_pick.strip(), cur_auth)
            cfg["auth_provider"] = chosen_auth
            print(f"\n  {bold('OAuth providers (for useSocialAuth hook):')}")
            print(f"    {cyan('1')} google  {cyan('2')} microsoft  {cyan('3')} apple  {cyan('4')} github  {dim('(or none)')}")
            oauth_raw = prompt("Select OAuth providers (comma-separated)", "google,microsoft")
            cfg["oauth_providers"] = parse_oauth_list(oauth_raw)
            auth_pkgs = AUTH_PROVIDERS[chosen_auth]["packages"]
            assert isinstance(auth_pkgs, list)
            if auth_pkgs:
                cfg["install_auth_sdk"] = prompt_bool(
                    f"Install {', '.join(auth_pkgs)} with {cfg['pm']}?", True
                )
            else:
                cfg["install_auth_sdk"] = False
            other_auth_pkgs = [
                pkg for pid, pdata in AUTH_PROVIDERS.items() if pid != chosen_auth for pkg in pdata["packages"]
            ]
            other_auth_inst = _installed_in_project(other_auth_pkgs)
            if other_auth_inst:
                cfg["remove_inactive_auth_pkgs"] = prompt_bool(
                    f"Remove inactive auth package(s) ({', '.join(other_auth_inst)})?", False
                )
            else:
                cfg["remove_inactive_auth_pkgs"] = False
        else:
            print(red("  ✗ Please enter a number from 0 to 11."))
            continue

        if args.dry_run:
            changed = apply_config(cfg, dry_run=True)
            if choice == "5":
                changed.extend(apply_package_manager(str(cfg["pm"]), bool(cfg["delete_other_pm"]), dry_run=True))
            if choice == "6":
                target_mode = str(cfg["mode"])
                remove_inactive = bool(cfg.get("remove_inactive_mode_pkgs", True))
                changed.extend(apply_runtime_mode(target_mode, dry_run=True, remove_inactive=remove_inactive))
                if target_mode != current_mode or missing_mode_packages(target_mode):
                    pm_cmd = str(
                        sync_mode_dependencies(
                            target_mode, str(cfg["pm"]), dry_run=True, remove_inactive=remove_inactive
                        )["command"]
                    )
                    changed.append(f"would run: {pm_cmd} (sync {target_mode} dependencies)")
            if choice == "7":
                changed.extend(apply_ndk_version(str(cfg["ndk_version"]), dry_run=True, reanimated_cxx_dir=str(cfg.get("reanimated_cxx_dir", ""))))
            if choice == "8" and cfg.get("run_reset_project"):
                changed.append("would run: node scripts/reset-project.js --yes (Home + Settings)")
            if choice == "9":
                changed.extend(apply_ai_docs(str(cfg.get("ai_docs", "bootstrap")), cfg, dry_run=True))
            if choice == "10":
                ap = str(cfg.get("auth_provider", "custom"))
                changed.extend(apply_auth_provider(ap, dry_run=True, oauth_providers=list(cfg.get("oauth_providers", ["google", "microsoft"]))))
                preview_a = sync_auth_dependencies(
                    ap,
                    str(cfg["pm"]),
                    dry_run=True,
                    install_sdk=bool(cfg.get("install_auth_sdk", False)),
                    remove_inactive=bool(cfg.get("remove_inactive_auth_pkgs", False)),
                )
                if preview_a["command"] != "(no SDK changes needed)":
                    changed.append(f"would run: {preview_a['command']}")
            print(yellow("\nDRY RUN — would update:"))
            for item in changed or ["(no changes)"]:
                print(f"  • {item}")
            continue

        if not prompt_bool("Apply these changes?", True):
            print(yellow("Skipped."))
            continue

        changed = apply_config(cfg, dry_run=False)
        if choice == "5":
            changed.extend(apply_package_manager(str(cfg["pm"]), bool(cfg["delete_other_pm"]), dry_run=False))
        mode_install_result: dict[str, object] | None = None
        if choice == "6":
            target_mode = str(cfg["mode"])
            target_pm = str(cfg["pm"])
            remove_inactive = bool(cfg.get("remove_inactive_mode_pkgs", True))
            mode_changed = target_mode != current_mode
            _, rem_candidates = _mode_package_specs(target_mode)
            pkgs_to_remove = _installed_in_project(rem_candidates) if remove_inactive else []
            changed.extend(apply_runtime_mode(target_mode, dry_run=False, remove_inactive=remove_inactive))
            missing_before = missing_mode_packages(target_mode)
            if mode_changed or missing_before or pkgs_to_remove:
                preview = sync_mode_dependencies(
                    target_mode,
                    target_pm,
                    dry_run=True,
                    previous_remove_pkgs=pkgs_to_remove,
                    remove_inactive=remove_inactive,
                )
                reason = "mode changed" if mode_changed else (
                    f"removing {', '.join(pkgs_to_remove)}" if pkgs_to_remove else f"missing {', '.join(missing_before)}"
                )
                print(cyan(f"\n→ Running `{preview['command']}` ({reason})..."))
                mode_install_result = sync_mode_dependencies(
                    target_mode,
                    target_pm,
                    dry_run=False,
                    previous_remove_pkgs=pkgs_to_remove,
                    remove_inactive=remove_inactive,
                )
                if mode_install_result["ok"]:
                    changed.append(f"ran: {mode_install_result['command']}")
                    if mode_install_result.get("warning"):
                        print(yellow(f"  ⚠ {mode_install_result['warning']}"))
                else:
                    err_tail = str(mode_install_result.get("stderr_tail", "")).strip()
                    print(red(f"  ✗ `{mode_install_result['command']}` failed (exit {mode_install_result.get('returncode')})."))
                    if err_tail:
                        print(dim(f"    {err_tail.splitlines()[-1]}"))
                    print(yellow(f"  ! Run `{mode_install_result['command']}` manually to finish syncing dependencies."))
        if choice == "7":
            changed.extend(apply_ndk_version(str(cfg["ndk_version"]), dry_run=False, run_prebuild=bool(cfg.get("run_prebuild", False)), pm=str(cfg["pm"]), reanimated_cxx_dir=str(cfg.get("reanimated_cxx_dir", ""))))
        if choice == "8" and cfg.get("run_reset_project"):
            rp_res = run_reset_project(dry_run=False, yes=True)
            changed.append("ran: scripts/reset-project.js (Home + Settings)" if rp_res["ok"] else f"reset-project failed: {rp_res.get('stderr_tail', '')}")
        if choice == "9":
            changed.extend(apply_ai_docs(str(cfg.get("ai_docs", "bootstrap")), cfg, dry_run=False))
        if choice == "10":
            ap = str(cfg.get("auth_provider", "custom"))
            changed.extend(apply_auth_provider(ap, dry_run=False, oauth_providers=list(cfg.get("oauth_providers", ["google", "microsoft"]))))
            a_res = sync_auth_dependencies(
                ap,
                str(cfg["pm"]),
                dry_run=False,
                install_sdk=bool(cfg.get("install_auth_sdk", False)),
                remove_inactive=bool(cfg.get("remove_inactive_auth_pkgs", False)),
            )
            if a_res["command"] != "(no SDK changes needed)":
                if a_res["ok"]:
                    changed.append(f"ran: {a_res['command']}")
                else:
                    print(red(f"  ✗ `{a_res['command']}` failed (exit {a_res.get('returncode')})."))
                    print(yellow(f"  ! Run `{a_res['command']}` manually."))
        save_state(cfg, dry_run=False)
        print(green("\n✓ Updated!"))
        for item in changed:
            print(f"  {green('•')} {item}")
        if choice == "6":
            pm_info = PM_CONFIG.get(str(cfg["pm"]), PM_CONFIG["pnpm"])
            print(bold("\nNext steps:"))
            print(f"  • Clear Metro cache: {cyan(pm_info['run_prefix'] + 'start --clear')}")
            if cfg["mode"] == "dev-build":
                print(f"  • Rebuild native app: {cyan(pm_info['run_prefix'] + 'android')} (or {cyan(pm_info['run_prefix'] + 'ios')})")
            else:
                print(f"  • {dim('Expo Go works directly without a native rebuild.')}")
        if not prompt_bool("Configure another category?", False):
            break


def run_full_wizard(args: argparse.Namespace) -> None:
    current = detect_current_values()

    if not args.json:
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
        print(f"  {cyan('1')} Development Build {dim('(pure MMKV + Nitro — fastest, full native support) [default]')}")
        print(f"  {cyan('2')} Expo Go           {dim('(pure AsyncStorage — instant preview, no native rebuild)')}")
        choice = prompt("Choose runtime mode (1 or 2)", "1")
        runtime_mode = "expo-go" if choice.strip() == "2" else "dev-build"
    else:
        runtime_mode = "dev-build"

    _, wiz_other_candidates = _mode_package_specs(runtime_mode)
    wiz_other_installed = _installed_in_project(wiz_other_candidates)
    if interactive and wiz_other_installed:
        other_list = ", ".join(wiz_other_installed)
        remove_inactive_mode_pkgs = prompt_bool(
            f"Remove inactive package(s) ({other_list})? (No keeps them installed)",
            True,
        )
    else:
        remove_inactive_mode_pkgs = True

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
        "remove_inactive_mode_pkgs": remove_inactive_mode_pkgs,
        "pm": pm,
        "delete_other_pm": delete_other_pm,
        "reset_git": reset_git,
        "remove_cli_docs": remove_cli_docs,
        "replace_readme": replace_readme,
    }

    if not args.json:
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
        ("Runtime Mode", "Development Build (pure MMKV + Nitro)" if runtime_mode == "dev-build" else "Expo Go (pure AsyncStorage)"),
        ("Brand BG Color", bg_color),
        ("Reset Git", "Yes" if reset_git else "No"),
        ("Remove cli/ & docs/", "Yes" if remove_cli_docs else "No"),
        ("Swap README.md", "Yes" if replace_readme else "No"),
    ]
    if not args.json:
        for k, v in rows:
            print(f"  {cyan(k.ljust(20))} {v}")
        print()

    prev_mode = detect_current_mode()
    wiz_mode = str(cfg["mode"])
    wiz_pm = str(cfg["pm"])
    wiz_remove_inactive = bool(cfg.get("remove_inactive_mode_pkgs", True))
    wiz_pkgs_to_remove = wiz_other_installed if wiz_remove_inactive else []
    if args.dry_run:
        changed = apply_config(cfg, dry_run=True)
        changed.extend(apply_runtime_mode(wiz_mode, dry_run=True, remove_inactive=wiz_remove_inactive))
        changed.extend(apply_package_manager(wiz_pm, bool(cfg["delete_other_pm"]), dry_run=True))
        if wiz_mode != prev_mode or wiz_pkgs_to_remove or ((ROOT / "node_modules").exists() and missing_mode_packages(wiz_mode)):
            preview_sync = sync_mode_dependencies(
                wiz_mode,
                wiz_pm,
                dry_run=True,
                previous_remove_pkgs=wiz_pkgs_to_remove,
                remove_inactive=wiz_remove_inactive,
            )
            changed.append(f"would run: {preview_sync['command']} (sync {wiz_mode} dependencies)")
        print(yellow("DRY RUN — no files were modified."))
        print("Would update:")
        for item in changed:
            print(f"  • {item}")
        return

    if not args.yes and not prompt_bool("Apply these changes?", True):
        print(yellow("Aborted — no files were modified."))
        return

    changed = apply_config(cfg, dry_run=False)
    changed.extend(apply_runtime_mode(wiz_mode, dry_run=False, remove_inactive=wiz_remove_inactive))
    changed.extend(apply_package_manager(wiz_pm, bool(cfg["delete_other_pm"]), dry_run=False))
    ndk_version = args.ndk_version or detect_current_ndk_setting()
    cfg["ndk_version"] = ndk_version
    reanimated_cxx_dir = args.reanimated_cxx_dir or ""
    cfg["reanimated_cxx_dir"] = reanimated_cxx_dir
    changed.extend(apply_ndk_version(ndk_version, dry_run=False, reanimated_cxx_dir=reanimated_cxx_dir))
    ai_docs_mode = args.ai_docs or "init"
    changed.extend(apply_ai_docs(ai_docs_mode, cfg, dry_run=False))
    save_state(cfg, dry_run=False)
    do_install = bool(args.install or args.preset == "full")
    do_verify = bool(args.verify or args.preset == "full")
    actions = run_orchestrator_actions(wiz_pm, do_install, do_verify, dry_run=False)
    mode_needs_sync = wiz_mode != prev_mode or bool(wiz_pkgs_to_remove) or (
        (ROOT / "node_modules").exists() and bool(missing_mode_packages(wiz_mode))
    )
    if mode_needs_sync:
        if not args.json:
            preview_sync = sync_mode_dependencies(
                wiz_mode,
                wiz_pm,
                dry_run=True,
                previous_remove_pkgs=wiz_pkgs_to_remove,
                remove_inactive=wiz_remove_inactive,
            )
            print(cyan(f"\n→ Running `{preview_sync['command']}` (syncing {wiz_mode} dependencies)..."))
        mode_res = sync_mode_dependencies(
            wiz_mode,
            wiz_pm,
            dry_run=False,
            previous_remove_pkgs=wiz_pkgs_to_remove,
            remove_inactive=wiz_remove_inactive,
        )
        actions.append(mode_res)
        if mode_res["ok"]:
            changed.append(f"ran: {mode_res['command']}")
            if not args.json and mode_res.get("warning"):
                print(yellow(f"  ⚠ {mode_res['warning']}"))
        elif not args.json:
            err_tail = str(mode_res.get("stderr_tail", "")).strip()
            print(red(f"  ✗ `{mode_res['command']}` failed (exit {mode_res.get('returncode')})."))
            if err_tail:
                print(dim(f"    {err_tail.splitlines()[-1]}"))
            print(yellow(f"  ! Run `{mode_res['command']}` manually to finish syncing dependencies."))
    if args.json:
        all_ok = all(a["ok"] for a in actions)
        print(json.dumps({"ok": all_ok, "dry_run": False, "changed": changed, "actions": actions, "config": cfg}, indent=2))
        if not all_ok:
            sys.exit(1)
        return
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
    print(bold("Tip — Re-run anytime for all features:"))
    print(f"  Run {cyan('python setup.py')} again to open the full Configuration Menu:")
    print(f"  {dim('• App Identity, Store/Bundle IDs, Expo/EAS, Env & Branding')}")
    print(f"  {dim('• Package Manager & Runtime Mode (MMKV ↔ Expo Go with keep/remove control)')}")
    print(f"  {dim('• Android NDK auto-detection & Windows MAX_PATH CMake fix')}")
    print(f"  {dim('• Template Cleanup & two-tier AI Agent Docs (.ai/human + .ai/agent)')}")
    print()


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


def _read_frontmatter_status(path: Path) -> str:
    if not path.exists():
        return "missing"
    head = path.read_text(encoding="utf-8")[:300]
    m = re.search(r"^status:\s*(.+)$", head, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def get_ai_docs_status() -> dict[str, object]:
    human_dir = ROOT / ".ai" / "human"
    agent_dir = ROOT / ".ai" / "agent"
    return {
        "index_exists": (agent_dir / "INDEX.md").exists(),
        "handoff_exists": (agent_dir / "handoff.md").exists(),
        "human_rules_status": _read_frontmatter_status(human_dir / "rules.md"),
        "human_goals_status": _read_frontmatter_status(human_dir / "goals.md"),
        "human_decisions_status": _read_frontmatter_status(human_dir / "decisions.md"),
    }


def apply_ai_docs(mode: str, cfg: dict[str, object], dry_run: bool) -> list[str]:
    if mode == "keep":
        return []

    human_dir = ROOT / ".ai" / "human"
    agent_dir = ROOT / ".ai" / "agent"
    changed: list[str] = []

    name = str(cfg.get("name", "rn-template"))
    slug = str(cfg.get("slug", "rn-template"))
    package = str(cfg.get("package", "com.sameer.rntemplate"))
    pm = str(cfg.get("pm", "pnpm"))

    features_dir = ROOT / "src" / "features"
    features = (
        sorted(d.name for d in features_dir.iterdir() if d.is_dir())
        if features_dir.exists()
        else []
    )
    features_str = ", ".join(f"`{f}/`" for f in features) if features else "`(none)`"

    def write_if_needed(path: Path, content: str, force: bool = False) -> None:
        if path.exists() and not force:
            return
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        changed.append(str(path.relative_to(ROOT)))

    # Human docs — NEVER overwrite status: human-authored
    rules_path = human_dir / "rules.md"
    goals_path = human_dir / "goals.md"
    rules_status = _read_frontmatter_status(rules_path)
    goals_status = _read_frontmatter_status(goals_path)

    if mode == "bootstrap":
        if rules_status in ("missing", "unset"):
            draft_rules = f"""---
status: agent-draft
owner: human
priority: highest
---

# Project Rules & Constraints (Agent Draft — Review Recommended)

> Bootstrapped by `setup.py --ai-docs bootstrap`. Edit as needed and change `status: human-authored` to lock this file.

## Non-Negotiable Rules

- Keep changes minimal, typed (strict TypeScript), and scoped to the task.
- Always run `{pm} run type-check`, `{pm} run lint`, `{pm} run lint:translations`, and `{pm} run test` before handing off.
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
- Keep `.ai/agent/` synchronized 1:1 with meaningful codebase changes.

## Protected Areas

- `app.config.ts` / `env.ts` (`{name}` / `{package}`)
- `.github/workflows/`
- `src/lib/storage.tsx` (auto-switching Expo Go ↔ MMKV adapter)
"""
            write_if_needed(rules_path, draft_rules, force=True)

        if goals_status in ("missing", "unset"):
            draft_goals = f"""---
status: agent-draft
owner: human
priority: highest
---

# Product Goals & Non-Goals (Agent Draft — Review Recommended)

> Bootstrapped by `setup.py --ai-docs bootstrap`. Edit with your real product goals and change `status: human-authored`.

## Vision

- `{name}` (`{slug}`) — cross-platform React Native app built on Expo SDK 58.

## Current Priorities

1. Complete core feature modules and connect live API endpoints (`env.ts`).
2. Review and customize `.ai/human/rules.md` and `.ai/human/goals.md`.

## Non-Goals

- Do not eject or manually edit `android/` or `ios/` unless required.
"""
            write_if_needed(goals_path, draft_goals, force=True)

    # Agent docs — live 1:1 snapshot
    if mode in ("bootstrap", "reset"):
        handoff_content = f"""---
owner: agent
sync: 1:1 with codebase
---

# Session Handoff

## Current State

- **App**: `{name}` (`{slug}` · `{package}`)
- **Package manager**: `{pm}`
- **Features**: {features_str}
- **Storage**: Auto-detecting adapter (`src/lib/storage.tsx`: Expo Go `AsyncStorage` ↔ Native/Prod `react-native-mmkv`).

## Next Step for Incoming Agent

1. Check `.ai/human/rules.md` and `.ai/human/goals.md` (highest authority).
2. Read `.ai/agent/INDEX.md` and open only the files needed for your task.
"""
        write_if_needed(agent_dir / "handoff.md", handoff_content, force=True)

    elif mode == "init":
        if not (agent_dir / "INDEX.md").exists():
            write_if_needed(agent_dir / "INDEX.md", "# Agent Docs Index\n\nAdd task-to-file routing entries here.\n")
        if not (agent_dir / "handoff.md").exists():
            write_if_needed(agent_dir / "handoff.md", f"# Session Handoff\n\nApp: `{name}` (`{pm}`)\n")

    return changed


def get_status_payload() -> dict[str, object]:
    current = detect_current_values()
    state = load_state()
    pm = detect_current_pm()
    return {
        "initialized": bool(state),
        "state_file": str(STATE_FILE.name),
        "package_manager": pm,
        "runtime_mode": detect_current_mode(),
        "auth_provider": detect_current_auth_provider(),
        "android_ndk": {"configured": detect_current_ndk_setting(), **detect_installed_ndks()},
        "android_cmake": detect_installed_cmakes(),
        "runtime_storage": "auto (Expo Go: AsyncStorage, Native/Prod: MMKV)",
        "ai_docs": get_ai_docs_status(),
        "config": current,
        "node_version": subprocess.run(
            ["node", "-v"], cwd=ROOT, text=True, capture_output=True, check=False
        ).stdout.strip()
        if shutil.which("node")
        else None,
    }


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


def apply_config_file(args: argparse.Namespace) -> None:
    cfg_path = Path(args.config)
    if not cfg_path.exists():
        msg = f"Config file not found: {cfg_path}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(red(msg))
        sys.exit(1)

    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = "Config JSON must be an object."
        if args.json:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(red(msg))
        sys.exit(1)

    current = detect_current_values()
    name = str(raw.get("name", args.name if args.name is not None else current["name"]))
    slug = str(raw.get("slug", args.slug if args.slug is not None else slugify(name)))
    package = str(raw.get("package", args.package if args.package is not None else current["package"]))
    bundle_id = str(raw.get("bundle_id", args.bundle_id if args.bundle_id is not None else package))
    scheme = str(raw.get("scheme", args.scheme if args.scheme is not None else schemify(name)))
    owner = str(raw.get("owner", args.owner if args.owner is not None else current["owner"]))
    eas_project_id = str(raw.get("eas_project_id", args.eas_project_id if args.eas_project_id is not None else current["eas_project_id"]))
    version = str(raw.get("version", args.version if args.version is not None else current["version"]))
    api_url = str(raw.get("api_url", args.api_url if args.api_url is not None else current["api_url"]))
    repo_url = str(raw.get("repo_url", args.repo_url if args.repo_url is not None else current["repo_url"]))
    bg_color = str(raw.get("bg_color", args.bg_color if args.bg_color is not None else current["bg_color"]))
    pm = str(raw.get("pm", args.pm if args.pm is not None else detect_current_pm()))
    mode = str(raw.get("mode", args.mode if args.mode is not None else "dev-build"))
    delete_other_pm = bool(raw.get("delete_other_pm_files", args.delete_other_pm_files))
    reset_git = bool(raw.get("reset_git", args.reset_git))
    remove_cli_docs = bool(raw.get("remove_cli_docs", args.remove_cli_docs))
    replace_readme = bool(raw.get("replace_readme", args.replace_readme))
    do_install = bool(raw.get("install", args.install or args.preset == "full"))
    do_verify = bool(raw.get("verify", args.verify or args.preset == "full"))

    for field_name, val, fn in [
        ("slug", slug, validate_slug),
        ("package", package, validate_package_id),
        ("bundle_id", bundle_id, validate_package_id),
        ("scheme", scheme, validate_scheme),
        ("eas_project_id", eas_project_id, validate_uuid_or_empty),
        ("version", version, validate_semver),
        ("api_url", api_url, validate_url_or_empty),
        ("repo_url", repo_url, validate_url_or_empty),
        ("bg_color", bg_color, validate_hex_color),
    ]:
        err = fn(val)
        if err:
            if args.json:
                print(json.dumps({"ok": False, "error": f"Invalid {field_name}: {err}"}))
            else:
                print(red(f"Invalid {field_name}: {err}"))
            sys.exit(1)

    if pm not in PM_CONFIG:
        msg = f"Invalid pm: {pm}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}))
        else:
            print(red(msg))
        sys.exit(1)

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
        "mode": mode,
        "pm": pm,
        "delete_other_pm": delete_other_pm,
        "reset_git": reset_git,
        "remove_cli_docs": remove_cli_docs,
        "replace_readme": replace_readme,
    }

    prev_mode = detect_current_mode()
    mode_needs_install = mode != prev_mode or (
        (ROOT / "node_modules").exists() and bool(missing_mode_packages(mode))
    )
    if mode_needs_install and not do_install:
        do_install = True
    changed = apply_config(cfg, dry_run=args.dry_run)
    changed.extend(apply_runtime_mode(mode, dry_run=args.dry_run))
    changed.extend(apply_package_manager(pm, delete_other_pm, dry_run=args.dry_run))
    ndk_version = str(raw.get("ndk_version", args.ndk_version if args.ndk_version is not None else detect_current_ndk_setting()))
    cfg["ndk_version"] = ndk_version
    reanimated_cxx_dir = str(raw.get("reanimated_cxx_dir", args.reanimated_cxx_dir or ""))
    cfg["reanimated_cxx_dir"] = reanimated_cxx_dir
    changed.extend(apply_ndk_version(ndk_version, dry_run=args.dry_run, reanimated_cxx_dir=reanimated_cxx_dir))
    ai_docs_mode = str(raw.get("ai_docs", args.ai_docs if args.ai_docs is not None else "init"))
    changed.extend(apply_ai_docs(ai_docs_mode, cfg, dry_run=args.dry_run))
    save_state(cfg, dry_run=args.dry_run)
    actions = run_orchestrator_actions(pm, do_install, do_verify, args.dry_run)
    all_ok = all(a["ok"] for a in actions)

    if args.json:
        print(json.dumps({
            "ok": all_ok,
            "dry_run": args.dry_run,
            "changed": changed,
            "actions": actions,
            "config": cfg,
        }, indent=2))
    else:
        print(yellow("DRY RUN — no files were modified.") if args.dry_run else green("✓ Orchestrator setup complete!"))
        for item in changed:
            print(f"  • {item}")
        for act in actions:
            status = green("OK") if act["ok"] else red("FAILED")
            print(f"  [{status}] {act['step']}: {act['command']}")
    if not all_ok:
        sys.exit(1)


def main() -> None:
    args = parse_args()
    if args.schema:
        print(json.dumps(CONFIG_SCHEMA, indent=2))
        return
    if args.auth and not args.config and not args.name and not args.mode:
        pm = args.pm or detect_current_pm()
        oauth_list = parse_oauth_list(args.oauth) if args.oauth is not None else None
        changed = apply_auth_provider(args.auth, dry_run=args.dry_run, oauth_providers=oauth_list)
        a_res = sync_auth_dependencies(args.auth, pm, dry_run=args.dry_run, install_sdk=bool(args.install))
        state = load_state() or {}
        state["auth_provider"] = args.auth
        if oauth_list is not None:
            state["oauth_providers"] = oauth_list
        if not args.dry_run:
            save_state(state, dry_run=False)
        if args.json:
            print(json.dumps({"ok": bool(a_res["ok"]), "dry_run": args.dry_run, "auth_provider": args.auth, "changed": changed, "action": a_res}, indent=2))
        else:
            print(green(f"✓ Auth provider set to {args.auth}") if a_res["ok"] else red("✗ Auth SDK install failed"))
            for item in changed:
                print(f"  • {item}")
            if a_res["command"] != "(no SDK changes needed)":
                print(f"  → {a_res['command']}")
        if not a_res["ok"]:
            sys.exit(1)
        return
    if args.reset_project and not args.config and not args.name:
        rp = run_reset_project(dry_run=args.dry_run, yes=args.yes)
        if args.json:
            print(json.dumps({"ok": bool(rp["ok"]), "dry_run": args.dry_run, "action": rp}, indent=2))
        else:
            print(rp.get("stdout_tail", "").strip() or (green("✓ Project reset complete.") if rp["ok"] else red("✗ Reset failed.")))
            if not rp["ok"] and rp.get("stderr_tail"):
                print(red(str(rp["stderr_tail"]).strip()))
        if not rp["ok"]:
            sys.exit(1)
        return
    if args.status:
        payload = get_status_payload()
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(bold("rn-template status"))
            print(f"  Initialized:      {payload['initialized']}")
            print(f"  Package manager:  {payload['package_manager']}")
            print(f"  Node.js:          {payload['node_version'] or 'not found'}")
            print(f"  Storage:          {payload['runtime_storage']}")
            cfg = payload["config"]
            assert isinstance(cfg, dict)
            for k, v in cfg.items():
                print(f"  {k.ljust(17)} {v}")
        return
    if args.config:
        apply_config_file(args)
        return
    has_cli_overrides = any(
        getattr(args, attr, None) not in (None, False)
        for attr in (
            "name",
            "slug",
            "package",
            "bundle_id",
            "scheme",
            "owner",
            "eas_project_id",
            "version",
            "api_url",
            "repo_url",
            "bg_color",
            "pm",
            "mode",
            "delete_other_pm_files",
            "reset_git",
            "remove_cli_docs",
            "replace_readme",
            "ndk_version",
            "reanimated_cxx_dir",
            "ai_docs",
            "yes",
            "full",
        )
    )
    if load_state() and not has_cli_overrides:
        run_category_menu(args)
    else:
        run_full_wizard(args)


if __name__ == "__main__":
    main()
