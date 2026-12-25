"""Android NDK auto-detection, CMake version pinning, and Windows MAX_PATH `.cxx` fixes."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from typing import Optional

from . import ui
from .pm import PM_CONFIG
from .ui import load_state, update_file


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
    gp = ui.ROOT / "android" / "gradle.properties"
    if gp.exists():
        m = re.search(r"^android\.ndkVersion\s*=\s*(.+)$", gp.read_text(encoding="utf-8"), re.MULTILINE)
        if m:
            return m.group(1).strip()
    return "auto"


def _default_cxx_dir() -> str:
    drive = ui.ROOT.drive.rstrip(":\\/") if ui.ROOT.drive else ""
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

    if run_prebuild and not (ui.ROOT / "android").exists() and not dry_run:
        run_prefix = PM_CONFIG.get(pm, PM_CONFIG["pnpm"])["run_prefix"].strip().split()
        subprocess.run([*run_prefix, "prebuild:development"], cwd=ui.ROOT, check=False)
        changed.append("ran prebuild:development to generate android/")

    gradle_props = ui.ROOT / "android" / "gradle.properties"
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

    for app_gradle in (ui.ROOT / "android" / "app" / "build.gradle", ui.ROOT / "android" / "app" / "src" / "build.gradle"):
        if app_gradle.exists():
            if _patch_app_build_gradle(app_gradle, resolved, resolved_path, dry_run):
                rel = app_gradle.relative_to(ui.ROOT).as_posix()
                suffix = f'ndkVersion="{resolved}", ndkPath="{resolved_path}"' if resolved_path else f'ndkVersion="{resolved}"'
                changed.append(f"{rel} ({suffix})")

    build_gradle = ui.ROOT / "android" / "build.gradle"
    if build_gradle.exists():
        if _patch_root_build_gradle(build_gradle, resolved, resolved_path, dry_run):
            changed.append(f"android/build.gradle (allprojects/subprojects NDK override={resolved})")

    if reanimated_cxx_dir.strip():
        cmake_info = detect_installed_cmakes()
        latest_cmake = cmake_info["latest"] if isinstance(cmake_info["latest"], str) else None
        if build_gradle.exists() and _patch_reanimated_cxx_dir(build_gradle, reanimated_cxx_dir, dry_run, cmake_version=latest_cmake):
            label = f"Reanimated CXX stagingDir={reanimated_cxx_dir}" + (f", cmake={latest_cmake}" if latest_cmake else "")
            changed.append(f"android/build.gradle ({label})")
        app_gradle = ui.ROOT / "android" / "app" / "build.gradle"
        if app_gradle.exists() and _patch_app_cxx_dir(app_gradle, reanimated_cxx_dir, dry_run, cmake_version=latest_cmake):
            label = f"App CXX stagingDir={reanimated_cxx_dir}_app" + (f", cmake={latest_cmake}" if latest_cmake else "")
            changed.append(f"android/app/build.gradle ({label})")

    return changed


