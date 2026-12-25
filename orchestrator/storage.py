"""Mode-isolated storage switching: pure MMKV (`dev-build`) vs pure AsyncStorage (`expo-go`)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

from . import ui
from .pm import PM_CONFIG, detect_current_pm
from .ui import _installed_in_project, load_state, run_step, update_file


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
        (ui.ROOT / "src" / "lib" / "hooks" / "use-is-first-time.tsx", "useMMKVBoolean", "useStorageBoolean"),
        (ui.ROOT / "src" / "lib" / "hooks" / "use-selected-theme.tsx", "useMMKVString", "useStorageString"),
        (ui.ROOT / "src" / "lib" / "i18n" / "utils.tsx", "useMMKVString", "useStorageString"),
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
            changed.append(f"{fpath.relative_to(ui.ROOT)} (migrated {old_hook} -> {new_hook})")
    return changed


def apply_runtime_mode(mode: str, dry_run: bool, remove_inactive: bool = True) -> list[str]:
    """Dynamically swap storage layer so ONLY the active backend exists (zero unused requires)."""
    changed: list[str] = []
    pkg_path = ui.ROOT / "package.json"
    storage_path = ui.ROOT / "src" / "lib" / "storage.tsx"
    jest_setup_path = ui.ROOT / "jest-setup.ts"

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
    nm_dir = ui.ROOT / "node_modules"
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



def detect_current_mode() -> str:
    state = load_state()
    if state and state.get("mode") in ("dev-build", "expo-go"):
        return str(state["mode"])
    pkg_json = ui.ROOT / "package.json"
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




